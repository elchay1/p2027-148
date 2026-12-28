#!/usr/bin/env python3
"""
Bit-Exact Golden Reference Model & Test-Vector Generator for Block 01: async_to_sync
Project: FPGA Project p-2027-148
Target Device: xczu3eg-sbva484-1-e (Ultra96-V2)

Implements Section 5 of block_spec.md and interface_contract.h with 100% bit-level precision.
Zero external dependencies (Python 3 standard library only).
"""

import ast
import os
import random
import struct
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

# ============================================================================
# Shared Interface Contract Constants (mirrors interface_contract.h)
# ============================================================================
A2S_DEFAULT_BIN_WIDTH_US = 1000
A2S_SENSOR_WIDTH = 1280
A2S_SENSOR_HEIGHT = 720

# Input 64-bit DDR Event Word Bitfields (evt3-fpga compatible)
A2S_IN_X_SHIFT = 0
A2S_IN_X_MASK = 0x7FF               # bits [10:0]  (11 bits)
A2S_IN_Y_SHIFT = 11
A2S_IN_Y_MASK = 0x7FF               # bits [21:11] (11 bits)
A2S_IN_P_SHIFT = 22
A2S_IN_P_MASK = 0x1                 # bit  [22]    (1 bit)
A2S_IN_T_SHIFT = 23
A2S_IN_T_MASK = 0xFFFFFFFFFF        # bits [62:23] (40 bits)

# Output 24-bit AXI4-Stream TDATA Bitfields (aoc-fpga v2 compatible)
A2S_OUT_X_SHIFT = 0
A2S_OUT_X_MASK = 0x7FF              # bits [10:0]  (11 bits)
A2S_OUT_Y_SHIFT = 11
A2S_OUT_Y_MASK = 0x3FF              # bits [20:11] (10 bits)
A2S_OUT_P_SHIFT = 21
A2S_OUT_P_MASK = 0x1                # bit  [21]    (1 bit)

# Output packed 32-bit verification record
A2S_VERIF_TUSER_BIT = 24
A2S_VERIF_TLAST_BIT = 25

# Configuration Flags (AXI-Lite 'flags' register)
A2S_FLAG_AUTO_ORIGIN = 1 << 0
A2S_FLAG_CLOSE_FINAL_BIN = 1 << 1
A2S_FLAGS_DEFAULT = A2S_FLAG_AUTO_ORIGIN | A2S_FLAG_CLOSE_FINAL_BIN

# Status Flags (AXI-Lite 'status_o' register)
A2S_STATUS_OK = 0
A2S_STATUS_INVALID_CFG = 1 << 0
A2S_STATUS_BEFORE_ORIGIN = 1 << 1
A2S_STATUS_OUT_OF_ORDER = 1 << 2

# Default real AoC sample path
REAL_AOC_NPZ_PATH = Path(
    r"C:\Users\codac\Desktop\פורייקט הנדסי שווה ביותר\aoc-fpga-main\v2\pynq\data\events_sample.npz"
)


# ============================================================================
# Bit-Packing / Unpacking Helpers
# ============================================================================
def pack_ddr_event(x: int, y: int, p: int, timestamp_us: int) -> int:
    """Pack (x, y, p, timestamp_us) into a 64-bit DDR event word."""
    return (
        ((int(x) & A2S_IN_X_MASK) << A2S_IN_X_SHIFT)
        | ((int(y) & A2S_IN_Y_MASK) << A2S_IN_Y_SHIFT)
        | ((int(p) & A2S_IN_P_MASK) << A2S_IN_P_SHIFT)
        | ((int(timestamp_us) & A2S_IN_T_MASK) << A2S_IN_T_SHIFT)
    )


def unpack_ddr_event(word: int) -> Tuple[int, int, int, int]:
    """Unpack a 64-bit DDR event word into (x, y, p, timestamp_us)."""
    x = (word >> A2S_IN_X_SHIFT) & A2S_IN_X_MASK
    y = (word >> A2S_IN_Y_SHIFT) & A2S_IN_Y_MASK
    p = (word >> A2S_IN_P_SHIFT) & A2S_IN_P_MASK
    t = (word >> A2S_IN_T_SHIFT) & A2S_IN_T_MASK
    return x, y, p, t


def pack_event_tdata24(x: int, y: int, p: int) -> int:
    """Pack an event token's 24-bit AXI4-Stream TDATA word."""
    return (
        ((x & A2S_OUT_X_MASK) << A2S_OUT_X_SHIFT)
        | ((y & A2S_OUT_Y_MASK) << A2S_OUT_Y_SHIFT)
        | ((p & A2S_OUT_P_MASK) << A2S_OUT_P_SHIFT)
    )


def pack_verif_word(tdata24: int, tuser: int, tlast: int) -> int:
    """Pack (tdata24, tuser, tlast) into a 32-bit verification record."""
    return (
        (tdata24 & 0xFFFFFF)
        | ((tuser & 0x1) << A2S_VERIF_TUSER_BIT)
        | ((tlast & 0x1) << A2S_VERIF_TLAST_BIT)
    )


# ============================================================================
# Golden Reference Model (Section 5 of block_spec.md)
# ============================================================================
@dataclass
class GoldenResult:
    tokens: List[int]
    events_emitted: int
    bins_emitted: int
    empty_bins_emitted: int
    total_tokens: int
    status: int


def golden_async_to_sync(
    events_ddr: Sequence[int],
    bin_width_us: int,
    origin_time_us: int = 0,
    min_bins: int = 0,
    flags: int = A2S_FLAGS_DEFAULT,
) -> GoldenResult:
    """
    Bit-exact reference implementation of Block 01 (async_to_sync)
    following Section 5 of block_spec.md verbatim.
    """
    num_events = len(events_ddr)
    bin_width_us = int(bin_width_us) & 0xFFFFFFFF
    origin_time_us = int(origin_time_us) & 0xFFFFFFFFFFFFFFFF
    min_bins = int(min_bins) & 0xFFFFFFFF
    flags = int(flags) & 0xFFFFFFFF

    # Step 1: Reset outputs
    tokens: List[int] = []
    events_emitted = 0
    bins_emitted = 0
    empty_bins_emitted = 0
    total_tokens = 0
    status = A2S_STATUS_OK

    def emit_tick(last: bool) -> None:
        tokens.append(pack_verif_word(0, 1, 1 if last else 0))

    def emit_event(x: int, y: int, p: int, last: bool) -> None:
        tdata24 = pack_event_tdata24(x, y, p)
        tokens.append(pack_verif_word(tdata24, 0, 1 if last else 0))

    # Step 2: Check invalid bin_width_us
    if bin_width_us == 0:
        status |= A2S_STATUS_INVALID_CFG
        return GoldenResult(
            tokens=tokens,
            events_emitted=events_emitted,
            bins_emitted=bins_emitted,
            empty_bins_emitted=empty_bins_emitted,
            total_tokens=total_tokens,
            status=status,
        )

    # Step 3: Zero-event fast path
    if num_events == 0:
        for b in range(min_bins):
            emit_tick(last=(b + 1 == min_bins))
        bins_emitted = min_bins
        empty_bins_emitted = min_bins
        total_tokens = min_bins
        return GoldenResult(
            tokens=tokens,
            events_emitted=events_emitted,
            bins_emitted=bins_emitted,
            empty_bins_emitted=empty_bins_emitted,
            total_tokens=total_tokens,
            status=status,
        )

    # Step 4: Determine t0 and initialize bin state
    _, _, _, first_t = unpack_ddr_event(events_ddr[0])
    if flags & A2S_FLAG_AUTO_ORIGIN:
        t0 = first_t
    else:
        t0 = origin_time_us & A2S_IN_T_MASK

    bin_end = (t0 + bin_width_us) & 0xFFFFFFFFFFFFFFFF
    prev_t = t0
    bin_event_count = 0

    # Step 5: Main event processing loop
    for i in range(num_events):
        x, y, p, t = unpack_ddr_event(events_ddr[i])

        if t < t0:
            status |= A2S_STATUS_BEFORE_ORIGIN
            t = t0
        if t < prev_t:
            status |= A2S_STATUS_OUT_OF_ORDER
            t = prev_t
        prev_t = t

        while t >= bin_end:
            emit_tick(last=False)
            bins_emitted += 1
            if bin_event_count == 0:
                empty_bins_emitted += 1
            bin_event_count = 0
            bin_end = (bin_end + bin_width_us) & 0xFFFFFFFFFFFFFFFF

        is_last_event = (i == num_events - 1)
        will_emit_trailing_ticks = bool(flags & A2S_FLAG_CLOSE_FINAL_BIN) or (
            bins_emitted < min_bins
        )
        emit_event(x, y & A2S_OUT_Y_MASK, p, last=(is_last_event and not will_emit_trailing_ticks))
        events_emitted += 1
        bin_event_count += 1

    # Step 6: Trailing bin closure & min_bins padding
    if flags & A2S_FLAG_CLOSE_FINAL_BIN:
        extra_after_close = (
            (min_bins - (bins_emitted + 1)) if (bins_emitted + 1 < min_bins) else 0
        )
        emit_tick(last=(extra_after_close == 0))
        bins_emitted += 1
        if bin_event_count == 0:
            empty_bins_emitted += 1
        bin_event_count = 0

    while bins_emitted < min_bins:
        is_final = (bins_emitted + 1 == min_bins)
        emit_tick(last=is_final)
        bins_emitted += 1
        empty_bins_emitted += 1

    # Step 7: Total token count
    total_tokens = events_emitted + bins_emitted

    return GoldenResult(
        tokens=tokens,
        events_emitted=events_emitted,
        bins_emitted=bins_emitted,
        empty_bins_emitted=empty_bins_emitted,
        total_tokens=total_tokens,
        status=status,
    )


# ============================================================================
# Pure-Python .npz Reader (no numpy dependency required)
# ============================================================================
def _read_npy_from_zip(zf: zipfile.ZipFile, member: str) -> Tuple[dict, bytes]:
    with zf.open(member) as f:
        magic = f.read(6)
        if magic != b"\x93NUMPY":
            raise ValueError(f"Invalid .npy magic in {member}")
        major, _minor = struct.unpack("<BB", f.read(2))
        if major == 1:
            hdr_len = struct.unpack("<H", f.read(2))[0]
        else:
            hdr_len = struct.unpack("<I", f.read(4))[0]
        header = ast.literal_eval(f.read(hdr_len).decode("latin1"))
        raw = f.read()
    return header, raw


def load_real_aoc_events(npz_path: Path, max_events: int = 2000) -> Optional[List[int]]:
    """Load real Sony IMX636 events from an aoc-fpga .npz sample file."""
    if not npz_path.is_file():
        return None
    dtype_map = {
        "<u2": "H",
        "<i2": "h",
        "<u4": "I",
        "<i4": "i",
        "<u8": "Q",
        "<i8": "q",
        "|u1": "B",
        "|i1": "b",
    }
    try:
        with zipfile.ZipFile(npz_path, "r") as zf:
            names = set(zf.namelist())
            if not {"ex.npy", "ey.npy", "et.npy", "ep.npy"}.issubset(names):
                return None

            def unpack_1d(member: str) -> Tuple[int, ...]:
                hdr, raw = _read_npy_from_zip(zf, member)
                fmt_char = dtype_map[hdr["descr"]]
                count = hdr["shape"][0]
                return struct.unpack(f"<{count}{fmt_char}", raw)

            ex = unpack_1d("ex.npy")
            ey = unpack_1d("ey.npy")
            et = unpack_1d("et.npy")
            ep = unpack_1d("ep.npy")
    except Exception:
        return None

    n = min(len(ex), len(ey), len(et), len(ep), max_events)
    words = [
        pack_ddr_event(ex[i], ey[i], 1 if ep[i] > 0 else 0, et[i])
        for i in range(n)
    ]
    return words


# ============================================================================
# Test-Case Generators
# ============================================================================
@dataclass
class TestCase:
    case_name: str
    events_ddr: List[int]
    bin_width_us: int
    origin_time_us: int
    min_bins: int
    flags: int
    description: str


def build_test_suite() -> List[TestCase]:
    cases: List[TestCase] = []

    # ------------------------------------------------------------------
    # 01_nominal_multi_bin: 50 events across 5 consecutive 1ms bins,
    # mixed polarities, and all 4 sensor corner coordinates.
    # ------------------------------------------------------------------
    c1_events: List[int] = []
    corners = [(0, 0, 0), (1279, 0, 1), (0, 719, 1), (1279, 719, 0)]
    t_base = 10000
    for idx in range(50):
        b = idx // 10  # 10 events per bin across bins 0..4
        within_bin = (idx % 10) * 95  # 0, 95, ..., 855 us
        t = t_base + b * 1000 + within_bin
        if idx < len(corners):
            x, y, p = corners[idx]
        else:
            x = (idx * 37) % A2S_SENSOR_WIDTH
            y = (idx * 29) % A2S_SENSOR_HEIGHT
            p = idx & 1
        c1_events.append(pack_ddr_event(x, y, p, t))
    cases.append(
        TestCase(
            case_name="01_nominal_multi_bin",
            events_ddr=c1_events,
            bin_width_us=1000,
            origin_time_us=0,
            min_bins=0,
            flags=A2S_FLAGS_DEFAULT,
            description="50 events across 5 consecutive 1ms bins with edge coordinates and mixed polarities",
        )
    )

    # ------------------------------------------------------------------
    # 02_empty_gaps_at02: Deliberate 5ms, 20ms, and 50ms empty gaps
    # between sub-threshold event bursts (Acceptance Test AT-02).
    # ------------------------------------------------------------------
    c2_events: List[int] = []
    # Bin 0: 4 events
    for k, dt in enumerate([0, 120, 350, 780]):
        c2_events.append(pack_ddr_event(320 + k, 180 + k, k & 1, 1000 + dt))
    # 5ms gap -> bins 1..5 empty (5 empty bins); Burst 2 in bin 6
    for k, dt in enumerate([10, 200, 410, 620, 900]):
        c2_events.append(pack_ddr_event(640 + k, 360 + k, (k + 1) & 1, 7000 + dt))
    # 20ms gap -> bins 7..26 empty (20 empty bins); Burst 3 in bin 27
    for k, dt in enumerate([50, 500, 950]):
        c2_events.append(pack_ddr_event(960 + k, 540 + k, k & 1, 28000 + dt))
    # 50ms gap -> bins 28..77 empty (50 empty bins); Burst 4 in bin 78
    for k, dt in enumerate([0, 250, 500, 800]):
        c2_events.append(pack_ddr_event(100 + k, 700 - k, (k + 1) & 1, 79000 + dt))
    cases.append(
        TestCase(
            case_name="02_empty_gaps_at02",
            events_ddr=c2_events,
            bin_width_us=1000,
            origin_time_us=0,
            min_bins=0,
            flags=A2S_FLAGS_DEFAULT,
            description="AT-02 empty-tick injection across 5ms, 20ms, and 50ms zero-event idle gaps",
        )
    )

    # ------------------------------------------------------------------
    # 03_exact_boundary_1000us: Events landing at exact bin boundaries
    # (t0, t0+999, t0+1000, t0+1001, t0+2000, t0+3000).
    # ------------------------------------------------------------------
    t0_b = 5000
    boundary_offsets = [0, 999, 1000, 1001, 2000, 3000]
    c3_events = [
        pack_ddr_event(100 * i, 50 * i, i & 1, t0_b + off)
        for i, off in enumerate(boundary_offsets)
    ]
    cases.append(
        TestCase(
            case_name="03_exact_boundary_1000us",
            events_ddr=c3_events,
            bin_width_us=1000,
            origin_time_us=0,
            min_bins=0,
            flags=A2S_FLAGS_DEFAULT,
            description="Exact bin boundary timestamps: t0, t0+999, t0+1000, t0+1001, t0+2000, t0+3000",
        )
    )

    # ------------------------------------------------------------------
    # 04_dense_burst_single_bin: 500 events all within a single 1ms bin.
    # ------------------------------------------------------------------
    c4_events = [
        pack_ddr_event(
            (i * 13) % A2S_SENSOR_WIDTH,
            (i * 7) % A2S_SENSOR_HEIGHT,
            i & 1,
            20000 + (i * 999) // 500,
        )
        for i in range(500)
    ]
    cases.append(
        TestCase(
            case_name="04_dense_burst_single_bin",
            events_ddr=c4_events,
            bin_width_us=1000,
            origin_time_us=0,
            min_bins=0,
            flags=A2S_FLAGS_DEFAULT,
            description="500 dense events within a single 1ms bin (burst DDR read + 1 closing tick)",
        )
    )

    # ------------------------------------------------------------------
    # 05_zero_events_min_bins: num_events=0, min_bins=15.
    # ------------------------------------------------------------------
    cases.append(
        TestCase(
            case_name="05_zero_events_min_bins",
            events_ddr=[],
            bin_width_us=1000,
            origin_time_us=0,
            min_bins=15,
            flags=A2S_FLAGS_DEFAULT,
            description="num_events=0, min_bins=15 pure empty-tick injection",
        )
    )

    # ------------------------------------------------------------------
    # 06_explicit_origin_and_clamping: FLAG_AUTO_ORIGIN=0, explicit origin,
    # includes event before origin (STATUS_BEFORE_ORIGIN) and non-monotonic
    # event (STATUS_OUT_OF_ORDER).
    # ------------------------------------------------------------------
    c6_events = [
        pack_ddr_event(10, 20, 1, 9500),    # < origin (10000) -> BEFORE_ORIGIN, clamped to 10000
        pack_ddr_event(30, 40, 0, 10200),   # bin 0
        pack_ddr_event(50, 60, 1, 11500),   # crosses to bin 1 (prev_t = 11500)
        pack_ddr_event(70, 80, 0, 11100),   # < prev_t (11500) -> OUT_OF_ORDER, clamped to 11500
        pack_ddr_event(90, 100, 1, 13200),  # crosses bin 1 (non-empty) & bin 2 (empty) -> bin 3
        pack_ddr_event(110, 120, 0, 9000),  # < origin & < prev_t -> clamped to 13200, stays in bin 3
    ]
    cases.append(
        TestCase(
            case_name="06_explicit_origin_and_clamping",
            events_ddr=c6_events,
            bin_width_us=1000,
            origin_time_us=10000,
            min_bins=0,
            flags=A2S_FLAG_CLOSE_FINAL_BIN,  # AUTO_ORIGIN=0, CLOSE_FINAL_BIN=1
            description="Explicit origin_time_us=10000 with BEFORE_ORIGIN and OUT_OF_ORDER clamping",
        )
    )

    # ------------------------------------------------------------------
    # 07_invalid_cfg_zero_bin: bin_width_us=0 -> STATUS_INVALID_CFG, 0 tokens.
    # ------------------------------------------------------------------
    c7_events = [
        pack_ddr_event(100 + i, 200 + i, i & 1, 5000 + i * 100) for i in range(5)
    ]
    cases.append(
        TestCase(
            case_name="07_invalid_cfg_zero_bin",
            events_ddr=c7_events,
            bin_width_us=0,
            origin_time_us=0,
            min_bins=10,
            flags=A2S_FLAGS_DEFAULT,
            description="Invalid configuration bin_width_us=0 (STATUS_INVALID_CFG, 0 tokens)",
        )
    )

    # ------------------------------------------------------------------
    # 08_no_final_close_flag: FLAG_CLOSE_FINAL_BIN=0, min_bins=0.
    # Verifies TLAST=1 on the final event token itself.
    # ------------------------------------------------------------------
    c8_events = [
        pack_ddr_event(200 + i * 10, 100 + i * 5, i & 1, 4000 + (i // 4) * 1000 + (i % 4) * 200)
        for i in range(12)
    ]
    cases.append(
        TestCase(
            case_name="08_no_final_close_flag",
            events_ddr=c8_events,
            bin_width_us=1000,
            origin_time_us=0,
            min_bins=0,
            flags=A2S_FLAG_AUTO_ORIGIN,  # AUTO_ORIGIN=1, CLOSE_FINAL_BIN=0
            description="FLAG_CLOSE_FINAL_BIN=0, min_bins=0 (TLAST=1 asserted on final event token)",
        )
    )

    # ------------------------------------------------------------------
    # 09_real_aoc_sample: First 2,000 events from real AoC IMX636 recording
    # (falls back to realistic synthetic 2,000-event recording if absent).
    # ------------------------------------------------------------------
    real_events = load_real_aoc_events(REAL_AOC_NPZ_PATH, max_events=2000)
    if real_events is not None:
        c9_events = real_events
        c9_desc = f"Real AoC IMX636 sample ({len(real_events)} events from events_sample.npz)"
    else:
        rng = random.Random(2027148)
        c9_events = []
        raw_ev = []
        # Realistic 2,000-event recording across ~30ms with idle gaps + moving cluster + noise
        t_cursor = 10000
        for bin_idx in range(30):
            if bin_idx in (7, 8, 9, 18, 19, 20, 21):
                continue  # idle gaps
            cx = 200 + bin_idx * 25
            cy = 250 + (bin_idx * 7) % 200
            n_bin = 87 if bin_idx < 29 else 2000 - len(raw_ev)
            for _ in range(max(0, min(n_bin, 2000 - len(raw_ev)))):
                dt = rng.randint(0, 999)
                if rng.random() < 0.8:
                    x = max(0, min(A2S_SENSOR_WIDTH - 1, int(rng.gauss(cx, 18))))
                    y = max(0, min(A2S_SENSOR_HEIGHT - 1, int(rng.gauss(cy, 18))))
                else:
                    x = rng.randint(0, A2S_SENSOR_WIDTH - 1)
                    y = rng.randint(0, A2S_SENSOR_HEIGHT - 1)
                p = rng.randint(0, 1)
                raw_ev.append((t_cursor + bin_idx * 1000 + dt, x, y, p))
        raw_ev.sort(key=lambda e: e[0])
        c9_events = [pack_ddr_event(x, y, p, t) for (t, x, y, p) in raw_ev[:2000]]
        c9_desc = "Synthetic 2,000-event multi-bin recording with moving cluster + noise + idle gaps"

    cases.append(
        TestCase(
            case_name="09_real_aoc_sample",
            events_ddr=c9_events,
            bin_width_us=1000,
            origin_time_us=0,
            min_bins=0,
            flags=A2S_FLAGS_DEFAULT,
            description=c9_desc,
        )
    )

    return cases


# ============================================================================
# Invariant Checker & Vector Writer
# ============================================================================
def verify_result_invariants(tc: TestCase, res: GoldenResult) -> None:
    """Assert structural and protocol invariants on golden output."""
    assert len(res.tokens) == res.total_tokens, (
        f"{tc.case_name}: len(tokens)={len(res.tokens)} != total_tokens={res.total_tokens}"
    )
    assert res.total_tokens == res.events_emitted + res.bins_emitted, (
        f"{tc.case_name}: total_tokens != events_emitted + bins_emitted"
    )
    assert res.empty_bins_emitted <= res.bins_emitted, (
        f"{tc.case_name}: empty_bins_emitted > bins_emitted"
    )

    if res.total_tokens == 0:
        return

    event_count = 0
    tick_count = 0
    tlast_positions = []

    for idx, word in enumerate(res.tokens):
        assert (word >> 26) == 0, f"{tc.case_name}[{idx}]: upper bits [31:26] non-zero"
        tdata = word & 0xFFFFFF
        tuser = (word >> A2S_VERIF_TUSER_BIT) & 0x1
        tlast = (word >> A2S_VERIF_TLAST_BIT) & 0x1

        if tuser == 1:
            assert tdata == 0, f"{tc.case_name}[{idx}]: tick token has non-zero TDATA={tdata:#x}"
            tick_count += 1
        else:
            assert (tdata >> 22) == 0, f"{tc.case_name}[{idx}]: event token TDATA[23:22] non-zero"
            event_count += 1

        if tlast == 1:
            tlast_positions.append(idx)

    assert event_count == res.events_emitted, f"{tc.case_name}: event token count mismatch"
    assert tick_count == res.bins_emitted, f"{tc.case_name}: tick token count mismatch"
    assert tlast_positions == [res.total_tokens - 1], (
        f"{tc.case_name}: TLAST positions {tlast_positions} != [{res.total_tokens - 1}]"
    )


def write_test_vectors(out_dir: Path, cases: List[TestCase]) -> List[Tuple[TestCase, GoldenResult]]:
    out_dir.mkdir(parents=True, exist_ok=True)
    results: List[Tuple[TestCase, GoldenResult]] = []

    cases_txt_path = out_dir / "cases.txt"
    with cases_txt_path.open("w", encoding="utf-8", newline="\n") as cf:
        for tc in cases:
            cf.write(f"{tc.case_name}\n")

    for tc in cases:
        res = golden_async_to_sync(
            events_ddr=tc.events_ddr,
            bin_width_us=tc.bin_width_us,
            origin_time_us=tc.origin_time_us,
            min_bins=tc.min_bins,
            flags=tc.flags,
        )
        verify_result_invariants(tc, res)

        # Write <case>_input.bin (little-endian uint64 array)
        in_path = out_dir / f"{tc.case_name}_input.bin"
        with in_path.open("wb") as f:
            if tc.events_ddr:
                f.write(struct.pack(f"<{len(tc.events_ddr)}Q", *tc.events_ddr))

        # Write <case>_expected.bin (little-endian uint32 array)
        exp_path = out_dir / f"{tc.case_name}_expected.bin"
        with exp_path.open("wb") as f:
            if res.tokens:
                f.write(struct.pack(f"<{len(res.tokens)}I", *res.tokens))

        # Write <case>_meta.txt (exact key=value schema)
        meta_path = out_dir / f"{tc.case_name}_meta.txt"
        meta_lines = [
            f"case_name={tc.case_name}",
            f"num_events={len(tc.events_ddr)}",
            f"bin_width_us={tc.bin_width_us}",
            f"origin_time_us={tc.origin_time_us}",
            f"min_bins={tc.min_bins}",
            f"flags={tc.flags}",
            f"expected_events_emitted={res.events_emitted}",
            f"expected_bins_emitted={res.bins_emitted}",
            f"expected_empty_bins_emitted={res.empty_bins_emitted}",
            f"expected_total_tokens={res.total_tokens}",
            f"expected_status={res.status}",
        ]
        with meta_path.open("w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(meta_lines) + "\n")

        # Round-trip file size & binary readback check
        assert in_path.stat().st_size == len(tc.events_ddr) * 8
        assert exp_path.stat().st_size == res.total_tokens * 4

        results.append((tc, res))

    return results


def main() -> int:
    script_dir = Path(__file__).resolve().parent
    out_dir = script_dir / "test_vectors"
    cases = build_test_suite()
    results = write_test_vectors(out_dir, cases)

    header = (
        f"{'Case Name':<32} {'InEv':>6} {'BinUs':>6} {'MinB':>5} {'Flg':>3} | "
        f"{'EvOut':>6} {'Bins':>5} {'Empty':>5} {'Toks':>6} {'Stat':>4}"
    )
    print(header)
    print("-" * len(header))
    for tc, res in results:
        print(
            f"{tc.case_name:<32} {len(tc.events_ddr):>6} {tc.bin_width_us:>6} "
            f"{tc.min_bins:>5} {tc.flags:>3} | "
            f"{res.events_emitted:>6} {res.bins_emitted:>5} {res.empty_bins_emitted:>5} "
            f"{res.total_tokens:>6} {res.status:>4}"
        )
    print("-" * len(header))
    print(f"Generated {len(results)} test cases cleanly into: {out_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

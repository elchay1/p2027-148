#!/usr/bin/env python3
"""
Golden Reference Model & Test Vector Generator for Block 00: evt3_decoder
=========================================================================
Target Spec : blocks/00_evt3_decoder/01_spec/block_spec.md (Version 1.0 Frozen)
Contract    : blocks/00_evt3_decoder/01_spec/interface_contract.h
Precision   : 100% bit-exact 40-bit unsigned wrap-around arithmetic

Standard library only (no external dependencies).
"""

from __future__ import annotations

import os
import random
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import List, Sequence, Tuple

# =============================================================================
# Constants (mirroring interface_contract.h)
# =============================================================================

EVT3_TYPE_ADDR_Y = 0x0
EVT3_TYPE_ADDR_X = 0x2
EVT3_TYPE_VECT_BASE_X = 0x3
EVT3_TYPE_VECT_12 = 0x4
EVT3_TYPE_VECT_8 = 0x5
EVT3_TYPE_TIME_LOW = 0x6
EVT3_TYPE_TIME_HIGH = 0x8

EVT3_TIME_LOW_MOD = 4096
EVT3_TIME_FULL_MOD = 16777216          # 2^24 us = 16.777216 s
EVT3_TIME_40BIT_MASK = 0xFFFFFFFFFF    # 40-bit unsigned mask

EVT3_OUT_X_SHIFT = 0
EVT3_OUT_X_MASK = 0x7FF                # bits [10:0]  (11 bits)
EVT3_OUT_Y_SHIFT = 11
EVT3_OUT_Y_MASK = 0x7FF                # bits [21:11] (11 bits)
EVT3_OUT_P_SHIFT = 22
EVT3_OUT_P_MASK = 0x1                  # bit  [22]    (1 bit)
EVT3_OUT_T_SHIFT = 23
EVT3_OUT_T_MASK = 0xFFFFFFFFFF         # bits [62:23] (40 bits)

EVT3_FLAG_RESET_STATE = 1 << 0
EVT3_FLAG_EMIT_END_PKT = 1 << 1
EVT3_FLAGS_FIRST_CHUNK = EVT3_FLAG_RESET_STATE | EVT3_FLAG_EMIT_END_PKT
EVT3_FLAGS_NEXT_CHUNK = EVT3_FLAG_EMIT_END_PKT
EVT3_FLAGS_STREAM_CONT = 0

EVT3_STATUS_SHIFT_VALID = 1 << 0
EVT3_STATUS_WRAP_SEEN = 1 << 1
EVT3_STATUS_END_EMITTED = 1 << 2

EVT3_VERIF_TUSER_BIT = 0
EVT3_VERIF_TLAST_BIT = 1


# =============================================================================
# Bit-Packing Helpers
# =============================================================================

def pack_evt3_word(typ: int, payload: int) -> int:
    """Pack a 16-bit EVT3 word: TDATA[15:12] = typ, TDATA[11:0] = payload."""
    return ((typ & 0xF) << 12) | (payload & 0xFFF)


def word_addr_y(y: int) -> int:
    return pack_evt3_word(EVT3_TYPE_ADDR_Y, y & 0x7FF)


def word_addr_x(x: int, p: int) -> int:
    return pack_evt3_word(EVT3_TYPE_ADDR_X, ((p & 1) << 11) | (x & 0x7FF))


def word_vect_base_x(x_base: int, p: int) -> int:
    return pack_evt3_word(EVT3_TYPE_VECT_BASE_X, ((p & 1) << 11) | (x_base & 0x7FF))


def word_vect_12(mask12: int) -> int:
    return pack_evt3_word(EVT3_TYPE_VECT_12, mask12 & 0xFFF)


def word_vect_8(mask8: int) -> int:
    return pack_evt3_word(EVT3_TYPE_VECT_8, mask8 & 0xFF)


def word_time_low(t_low: int) -> int:
    return pack_evt3_word(EVT3_TYPE_TIME_LOW, t_low & 0xFFF)


def word_time_high(t_high: int) -> int:
    return pack_evt3_word(EVT3_TYPE_TIME_HIGH, t_high & 0xFFF)


def evt3_pack_event64(x: int, y: int, p: int, t_us: int) -> int:
    """Pack 64-bit output event word identical to interface_contract.h."""
    return (
        ((x & EVT3_OUT_X_MASK) << EVT3_OUT_X_SHIFT)
        | ((y & EVT3_OUT_Y_MASK) << EVT3_OUT_Y_SHIFT)
        | ((p & EVT3_OUT_P_MASK) << EVT3_OUT_P_SHIFT)
        | ((t_us & EVT3_OUT_T_MASK) << EVT3_OUT_T_SHIFT)
    )


def pack_verif_meta(tuser: int, tlast: int) -> int:
    """Pack 32-bit verification metadata: bit 0 = TUSER[0], bit 1 = TLAST."""
    return ((tuser & 1) << EVT3_VERIF_TUSER_BIT) | ((tlast & 1) << EVT3_VERIF_TLAST_BIT)


# =============================================================================
# Stateful Golden Decoder Model
# =============================================================================

@dataclass
class DecodeResult:
    packets: List[Tuple[int, int]]  # List of (tdata64, meta32)
    words_consumed: int
    events_emitted: int
    ignored_words: int
    wrap_count: int
    status: int

    @property
    def total_packets(self) -> int:
        return len(self.packets)


class Evt3DecoderGolden:
    """Bit-exact stateful golden model of Block 00 (evt3_decoder)."""

    def __init__(self) -> None:
        self.reset_state()

    def reset_state(self) -> None:
        self.current_y: int = 0
        self.current_x_base: int = 0
        self.current_pol: int = 0
        self.time_high: int = 0
        self.time_low: int = 0
        self.current_t_raw: int = 0
        self.time_high_wrap_offset: int = 0
        self.last_time_high: int = 0
        self.last_time_high_valid: bool = False
        self.timestamp_shift_base: int = 0
        self.timestamp_shift_valid: bool = False

    def _compute_t_raw(self) -> int:
        return (
            self.time_high_wrap_offset
            + ((self.time_high & 0xFFF) << 12)
            + (self.time_low & 0xFFF)
        ) & EVT3_TIME_40BIT_MASK

    def _get_t_out(self) -> int:
        if self.timestamp_shift_valid:
            return (self.current_t_raw - self.timestamp_shift_base) & EVT3_TIME_40BIT_MASK
        return self.current_t_raw & EVT3_TIME_40BIT_MASK

    def decode_chunk(self, words: Sequence[int], flags: int) -> DecodeResult:
        """
        Decode one DMA chunk of 16-bit EVT3 words.

        Parameters
        ----------
        words : Sequence[int]
            Input 16-bit EVT3 words (final element represents TLAST=1).
        flags : int
            Bitmask of EVT3_FLAG_RESET_STATE (bit 0) and EVT3_FLAG_EMIT_END_PKT (bit 1).
        """
        if flags & EVT3_FLAG_RESET_STATE:
            self.reset_state()

        packets: List[Tuple[int, int]] = []
        words_consumed = 0
        events_emitted = 0
        ignored_words = 0
        wrap_count = 0

        for raw_word in words:
            w = raw_word & 0xFFFF
            words_consumed += 1
            typ = (w >> 12) & 0xF
            payload = w & 0xFFF

            if typ == EVT3_TYPE_ADDR_Y:
                self.current_y = payload & 0x7FF

            elif typ == EVT3_TYPE_ADDR_X:
                self.current_pol = (payload >> 11) & 0x1
                x = payload & 0x7FF
                t_out = self._get_t_out()
                ev64 = evt3_pack_event64(x, self.current_y, self.current_pol, t_out)
                packets.append((ev64, pack_verif_meta(0, 0)))
                events_emitted += 1

            elif typ == EVT3_TYPE_VECT_BASE_X:
                self.current_pol = (payload >> 11) & 0x1
                self.current_x_base = payload & 0x7FF

            elif typ == EVT3_TYPE_VECT_12:
                t_out = self._get_t_out()
                for idx in range(12):
                    if (payload >> idx) & 0x1:
                        x = (self.current_x_base + idx) & 0x7FF
                        ev64 = evt3_pack_event64(x, self.current_y, self.current_pol, t_out)
                        packets.append((ev64, pack_verif_meta(0, 0)))
                        events_emitted += 1
                self.current_x_base = (self.current_x_base + 12) & 0x7FF

            elif typ == EVT3_TYPE_VECT_8:
                t_out = self._get_t_out()
                for idx in range(8):
                    if (payload >> idx) & 0x1:
                        x = (self.current_x_base + idx) & 0x7FF
                        ev64 = evt3_pack_event64(x, self.current_y, self.current_pol, t_out)
                        packets.append((ev64, pack_verif_meta(0, 0)))
                        events_emitted += 1
                self.current_x_base = (self.current_x_base + 8) & 0x7FF

            elif typ == EVT3_TYPE_TIME_LOW:
                self.time_low = payload & 0xFFF
                self.current_t_raw = self._compute_t_raw()

            elif typ == EVT3_TYPE_TIME_HIGH:
                new_high = payload & 0xFFF
                if self.last_time_high_valid and new_high < self.last_time_high:
                    self.time_high_wrap_offset = (
                        self.time_high_wrap_offset + EVT3_TIME_FULL_MOD
                    ) & EVT3_TIME_40BIT_MASK
                    wrap_count += 1
                self.time_high = new_high
                self.last_time_high = new_high
                self.last_time_high_valid = True
                self.current_t_raw = self._compute_t_raw()
                if not self.timestamp_shift_valid:
                    self.timestamp_shift_base = (
                        self.current_t_raw - EVT3_TIME_LOW_MOD
                    ) & EVT3_TIME_40BIT_MASK
                    self.timestamp_shift_valid = True

            else:
                ignored_words += 1

        emit_end_pkt = bool(flags & EVT3_FLAG_EMIT_END_PKT)
        if emit_end_pkt:
            packets.append((0, pack_verif_meta(1, 1)))

        status = 0
        if self.timestamp_shift_valid:
            status |= EVT3_STATUS_SHIFT_VALID
        if wrap_count > 0:
            status |= EVT3_STATUS_WRAP_SEEN
        if emit_end_pkt:
            status |= EVT3_STATUS_END_EMITTED

        return DecodeResult(
            packets=packets,
            words_consumed=words_consumed,
            events_emitted=events_emitted,
            ignored_words=ignored_words,
            wrap_count=wrap_count,
            status=status,
        )


# =============================================================================
# Test Case Builders (Cases 01..08 in exact execution order)
# =============================================================================

def build_case_01_single_events_basic() -> Tuple[str, List[int], int]:
    """
    Case 01: Single events basic.
    - Emits (x=0, y=0, p=0, t=0) before TIME_HIGH so TDATA==0 with TUSER=0, TLAST=0
      proves (0,0,0,0) is NOT mistaken for the end marker.
    - EVT_TIME_HIGH (initial shift_base test), EVT_TIME_LOW, EVT_ADDR_Y,
      multiple EVT_ADDR_X with both polarities, corner coords (0,0) and (1279,719).
    - flags=3 (RESET_STATE | EMIT_END_PKT).
    """
    words = [
        word_addr_y(0),
        word_addr_x(0, 0),          # (0, 0, 0, 0) -> tdata64 == 0, tuser=0, tlast=0
        word_time_high(0x005),      # shift_base = (5<<12) - 4096 = 16384
        word_time_low(0x123),       # t_out = 4096 + 0x123 = 4387
        word_addr_y(0),
        word_addr_x(0, 0),          # corner (0, 0), pol 0
        word_addr_x(0, 1),          # corner (0, 0), pol 1
        word_addr_y(719),
        word_addr_x(1279, 1),       # corner (1279, 719), pol 1
        word_addr_x(1279, 0),       # corner (1279, 719), pol 0
        word_time_low(0xFFF),       # t_out = 4096 + 4095 = 8191
        word_addr_y(360),
        word_addr_x(640, 1),
        word_addr_x(641, 0),
        word_time_high(0x006),      # t_out = 8192 + 4095 = 12287
        word_time_low(0x000),       # t_out = 8192
        word_addr_x(100, 1),
    ]
    return "01_single_events_basic", words, EVT3_FLAGS_FIRST_CHUNK


def build_case_02_vect12_and_vect8_expansion() -> Tuple[str, List[int], int]:
    """
    Case 02: VECT_BASE_X + dense/sparse/empty VECT_12 + VECT_8 expansion.
    Verifies automatic current_x_base += 12 and += 8 (including 11-bit wrap).
    flags=3.
    """
    words = [
        word_time_high(0x010),
        word_time_low(0x020),
        word_addr_y(100),
        word_vect_base_x(100, 1),
        word_vect_12(0xFFF),        # 12 events: x = 100..111; x_base -> 112
        word_vect_12(0x005),        # 2 events:  x = 112, 114; x_base -> 124
        word_vect_8(0xFF),          # 8 events:  x = 124..131; x_base -> 132
        word_vect_8(0xA5),          # 4 events:  x = 132, 134, 137, 139; x_base -> 140
        word_vect_12(0x000),        # 0 events:  x_base -> 152
        word_vect_8(0x01),          # 1 event:   x = 152; x_base -> 160
        word_time_low(0x040),
        word_addr_y(200),
        word_vect_base_x(2040, 0),  # test 11-bit wrap (2040..2047, 0..3)
        word_vect_12(0xFFF),        # 12 events; x_base -> 4
        word_vect_8(0x81),          # 2 events:  x = 4, 11; x_base -> 12
    ]
    return "02_vect12_and_vect8_expansion", words, EVT3_FLAGS_FIRST_CHUNK


def build_case_03_time_high_24bit_wrap() -> Tuple[str, List[int], int]:
    """
    Case 03: Explicit 24-bit rollover (two rollovers: 0xFFF -> 0x000 -> 0x001, twice).
    Verifies wrap_count == 2 and wrap_offset increments by 16777216 each time.
    flags=3.
    """
    words = [
        word_addr_y(50),
        word_time_high(0xFFE),
        word_time_low(0x100),
        word_addr_x(10, 1),
        word_time_high(0xFFF),
        word_time_low(0x200),
        word_addr_x(11, 0),
        word_time_high(0x000),      # Rollover #1: wrap_offset += 16777216
        word_time_low(0x010),
        word_addr_x(12, 1),
        word_time_high(0x001),
        word_time_low(0x020),
        word_addr_x(13, 0),
        word_time_high(0xFFF),
        word_time_low(0x300),
        word_addr_x(14, 1),
        word_time_high(0x000),      # Rollover #2: wrap_offset += 16777216
        word_time_low(0x005),
        word_addr_x(15, 0),
        word_time_high(0x001),
        word_addr_x(16, 1),
    ]
    return "03_time_high_24bit_wrap", words, EVT3_FLAGS_FIRST_CHUNK


def build_case_04_ignored_words_and_pre_high() -> Tuple[str, List[int], int]:
    """
    Case 04: Unsupported EVT3 word types (0x1, 0x7, 0xA, 0xF, plus others)
    and events arriving BEFORE the first EVT_TIME_HIGH (timestamp_shift_valid == 0).
    flags=3.
    """
    words = [
        pack_evt3_word(0x1, 0x123), # ignored #1
        word_time_low(0x050),       # t_raw = 80 (shift_valid == False)
        word_addr_y(10),
        word_addr_x(20, 1),         # pre-HIGH event: t_out == 80
        pack_evt3_word(0x7, 0x456), # ignored #2
        word_vect_base_x(30, 0),
        word_vect_8(0x03),          # 2 pre-HIGH events: x=30,31, t_out == 80
        pack_evt3_word(0xA, 0x789), # ignored #3
        pack_evt3_word(0xF, 0xABC), # ignored #4
        word_time_high(0x002),      # first HIGH -> shift_valid = True
        word_addr_x(40, 1),         # post-HIGH event: t_out == 4096
        pack_evt3_word(0x9, 0x111), # ignored #5
        pack_evt3_word(0xB, 0x222), # ignored #6
        pack_evt3_word(0xC, 0x333), # ignored #7
        pack_evt3_word(0xD, 0x444), # ignored #8
        pack_evt3_word(0xE, 0x555), # ignored #9
        word_time_low(0x100),
        word_addr_x(41, 0),
        pack_evt3_word(0x1, 0xFFF), # ignored #10
        pack_evt3_word(0xF, 0x000), # ignored #11
    ]
    return "04_ignored_words_and_pre_high", words, EVT3_FLAGS_FIRST_CHUNK


def build_case_05_multichunk_part1() -> Tuple[str, List[int], int]:
    """
    Case 05: First half of a continuous recording (flags=3: RESET_STATE | EMIT_END_PKT).
    Ends right after setting EVT_ADDR_Y, VECT_BASE_X, EVT_TIME_HIGH, EVT_TIME_LOW
    so Case 06 can immediately use persisted state.
    """
    words = [
        word_time_high(0x100),
        word_time_low(0x040),
        word_addr_y(200),
        word_addr_x(50, 1),
        word_addr_x(51, 0),
        # Establish state that must persist into Case 06:
        word_addr_y(250),
        word_vect_base_x(300, 1),
        word_time_high(0x101),
        word_time_low(0x080),
    ]
    return "05_multichunk_part1", words, EVT3_FLAGS_FIRST_CHUNK


def build_case_06_multichunk_part2_persist() -> Tuple[str, List[int], int]:
    """
    Case 06: Second half of the SAME recording (flags=2: EMIT_END_PKT only, RESET_STATE=0).
    Starts immediately with VECT_12, VECT_8, and EVT_ADDR_X WITHOUT re-sending
    ADDR_Y, VECT_BASE_X, or TIME_HIGH. Also tests wrap detection against
    persisted last_time_high (0x101 -> 0x050).
    """
    words = [
        word_vect_12(0x105),        # uses persisted y=250, x_base=300, pol=1, t from Part 1
        word_vect_8(0x03),          # uses updated x_base=312, persisted y=250, pol=1
        word_addr_x(400, 0),        # uses persisted y=250, t from Part 1
        word_time_low(0x200),       # uses persisted time_high=0x101
        word_addr_x(401, 1),
        word_time_high(0x050),      # < persisted last_time_high (0x101) -> triggers wrap!
        word_addr_x(402, 1),
    ]
    return "06_multichunk_part2_persist", words, EVT3_FLAGS_NEXT_CHUNK


def build_case_07_stream_no_end_pkt() -> Tuple[str, List[int], int]:
    """
    Case 07: Continuous streaming mode (flags=1: RESET_STATE only, EMIT_END_PKT=0).
    Verifies no (TUSER=1, TLAST=1) packet is emitted and EVT3_STATUS_END_EMITTED == 0.
    """
    words = [
        word_time_high(0x020),
        word_time_low(0x010),
        word_addr_y(120),
        word_addr_x(300, 1),
        word_vect_base_x(310, 0),
        word_vect_12(0x0F0),        # 4 events
        word_vect_8(0x0F),          # 4 events
        word_time_low(0x050),
        word_addr_x(350, 1),
    ]
    return "07_stream_no_end_pkt", words, EVT3_FLAG_RESET_STATE


def build_case_08_dense_burst_stress() -> Tuple[str, List[int], int]:
    """
    Case 08: 1,000 EVT3 words mixing VECT_12, VECT_8, ADDR_X, ADDR_Y, TIME_LOW,
    TIME_HIGH (including 24-bit wrap) and occasional ignored words.
    Deterministic PRNG seed, generating ~2,500+ decoded events, flags=3.
    """
    rng = random.Random(20270148)
    words: List[int] = []

    t_high = 0xFD0
    t_low = 0x000
    words.append(word_time_high(t_high))
    words.append(word_time_low(t_low))
    words.append(word_addr_y(rng.randint(0, 719)))
    words.append(word_vect_base_x(rng.randint(0, 1200), rng.randint(0, 1)))

    ignored_types = [0x1, 0x7, 0x9, 0xA, 0xB, 0xC, 0xD, 0xE, 0xF]

    while len(words) < 1000:
        r = rng.random()
        if r < 0.30:
            # Dense VECT_12 (~6 events avg)
            mask12 = rng.randint(1, 0xFFF)
            words.append(word_vect_12(mask12))
        elif r < 0.55:
            # Dense VECT_8 (~4 events avg)
            mask8 = rng.randint(1, 0xFF)
            words.append(word_vect_8(mask8))
        elif r < 0.72:
            # Single ADDR_X
            words.append(word_addr_x(rng.randint(0, 1279), rng.randint(0, 1)))
        elif r < 0.80:
            # Update VECT_BASE_X
            words.append(word_vect_base_x(rng.randint(0, 1200), rng.randint(0, 1)))
        elif r < 0.88:
            # Update ADDR_Y
            words.append(word_addr_y(rng.randint(0, 719)))
        elif r < 0.94:
            # Advance TIME_LOW
            t_low = (t_low + rng.randint(1, 500)) & 0xFFF
            words.append(word_time_low(t_low))
        elif r < 0.98:
            # Advance TIME_HIGH (wraps past 0xFFF -> 0x000)
            t_high = (t_high + rng.randint(1, 16)) & 0xFFF
            words.append(word_time_high(t_high))
        else:
            # Ignored word
            words.append(pack_evt3_word(rng.choice(ignored_types), rng.randint(0, 0xFFF)))

    assert len(words) == 1000
    return "08_dense_burst_stress", words, EVT3_FLAGS_FIRST_CHUNK


# =============================================================================
# Vector Serialization & Self-Verification
# =============================================================================

def write_case_files(
    out_dir: Path,
    case_name: str,
    words: Sequence[int],
    flags: int,
    res: DecodeResult,
) -> None:
    input_path = out_dir / f"{case_name}_input.bin"
    expected_path = out_dir / f"{case_name}_expected.bin"
    meta_path = out_dir / f"{case_name}_meta.txt"

    # <case>_input.bin: little-endian uint16 array
    input_bytes = struct.pack(f"<{len(words)}H", *(w & 0xFFFF for w in words))
    input_path.write_bytes(input_bytes)

    # <case>_expected.bin: little-endian 12-byte records (<QI)
    expected_chunks = [struct.pack("<QI", tdata64, meta32) for tdata64, meta32 in res.packets]
    expected_bytes = b"".join(expected_chunks)
    expected_path.write_bytes(expected_bytes)

    # <case>_meta.txt: exact key=value format
    meta_lines = [
        f"case_name={case_name}",
        f"num_words={len(words)}",
        f"flags={flags}",
        f"expected_words_consumed={res.words_consumed}",
        f"expected_events_emitted={res.events_emitted}",
        f"expected_ignored_words={res.ignored_words}",
        f"expected_wrap_count={res.wrap_count}",
        f"expected_status={res.status}",
        f"expected_total_packets={res.total_packets}",
    ]
    meta_path.write_text("\n".join(meta_lines) + "\n", encoding="utf-8")

    # Verify serialized sizes and invariants immediately
    assert input_path.stat().st_size == len(words) * 2
    assert expected_path.stat().st_size == res.total_packets * 12
    assert res.words_consumed == len(words)
    emit_end = 1 if (flags & EVT3_FLAG_EMIT_END_PKT) else 0
    assert res.total_packets == res.events_emitted + emit_end
    if emit_end:
        assert res.packets[-1] == (0, 3)
        assert (res.status & EVT3_STATUS_END_EMITTED) != 0
    else:
        assert (res.status & EVT3_STATUS_END_EMITTED) == 0
        for _, m in res.packets:
            assert m == 0


def generate_all_test_vectors(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)

    builders = [
        build_case_01_single_events_basic,
        build_case_02_vect12_and_vect8_expansion,
        build_case_03_time_high_24bit_wrap,
        build_case_04_ignored_words_and_pre_high,
        build_case_05_multichunk_part1,
        build_case_06_multichunk_part2_persist,
        build_case_07_stream_no_end_pkt,
        build_case_08_dense_burst_stress,
    ]

    # Single stateful decoder instance executes cases 01..08 in exact order!
    decoder = Evt3DecoderGolden()
    case_names: List[str] = []

    print(
        f"{'Case Name':<32} {'Words':>6} {'Flags':>5} {'Events':>7} "
        f"{'Ignored':>7} {'Wraps':>5} {'Status':>6} {'Pkts':>6} {'InB':>6} {'ExpB':>7}"
    )
    print("-" * 102)

    for builder in builders:
        case_name, words, flags = builder()
        res = decoder.decode_chunk(words, flags)
        write_case_files(out_dir, case_name, words, flags, res)
        case_names.append(case_name)

        # Case-specific invariant assertions
        if case_name == "01_single_events_basic":
            # First packet must be (0,0,0,0) with meta=0 (NOT end packet)
            assert res.packets[0] == (0, 0), f"Expected (0,0) first packet, got {res.packets[0]}"
            assert res.packets[-1] == (0, 3), "Expected end packet at tail"
        elif case_name == "02_vect12_and_vect8_expansion":
            assert res.events_emitted == 12 + 2 + 8 + 4 + 0 + 1 + 12 + 2
        elif case_name == "03_time_high_24bit_wrap":
            assert res.wrap_count == 2
            assert decoder.time_high_wrap_offset == 2 * EVT3_TIME_FULL_MOD
        elif case_name == "04_ignored_words_and_pre_high":
            assert res.ignored_words == 11
            # First 3 events occurred before first EVT_TIME_HIGH -> t_out == 0x50 == 80
            for idx in range(3):
                t_val = (res.packets[idx][0] >> EVT3_OUT_T_SHIFT) & EVT3_OUT_T_MASK
                assert t_val == 0x50, f"Pre-HIGH event {idx} expected t=80, got {t_val}"
        elif case_name == "06_multichunk_part2_persist":
            # First event must use persisted y=250, x=300, p=1 from Part 1
            ev0 = res.packets[0][0]
            x0 = (ev0 >> EVT3_OUT_X_SHIFT) & EVT3_OUT_X_MASK
            y0 = (ev0 >> EVT3_OUT_Y_SHIFT) & EVT3_OUT_Y_MASK
            p0 = (ev0 >> EVT3_OUT_P_SHIFT) & EVT3_OUT_P_MASK
            assert (x0, y0, p0) == (300, 250, 1), f"Persistence failed: {(x0, y0, p0)}"
            assert res.wrap_count == 1, "Expected wrap against persisted last_time_high"
        elif case_name == "07_stream_no_end_pkt":
            assert res.total_packets == res.events_emitted
            assert (res.status & EVT3_STATUS_END_EMITTED) == 0
        elif case_name == "08_dense_burst_stress":
            assert len(words) == 1000
            assert res.events_emitted >= 2500, f"Expected >=2500 events, got {res.events_emitted}"
            assert res.wrap_count >= 1, "Expected at least 1 wrap in stress test"

        print(
            f"{case_name:<32} {len(words):>6} {flags:>5} {res.events_emitted:>7} "
            f"{res.ignored_words:>7} {res.wrap_count:>5} {res.status:>6} "
            f"{res.total_packets:>6} {len(words)*2:>6} {res.total_packets*12:>7}"
        )

    (out_dir / "cases.txt").write_text("\n".join(case_names) + "\n", encoding="utf-8")
    print("-" * 102)
    print(f"Successfully generated and verified {len(case_names)} test cases in: {out_dir}")


if __name__ == "__main__":
    script_dir = Path(__file__).resolve().parent
    vectors_dir = script_dir / "test_vectors"
    generate_all_test_vectors(vectors_dir)

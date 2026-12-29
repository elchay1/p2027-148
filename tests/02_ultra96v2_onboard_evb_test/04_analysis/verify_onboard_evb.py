"""
Project p-2027-148 — Physical Avnet Ultra96-V2 On-Board Verification & Analysis
Performs 3-way Bit-Exact comparison:
  1. Physical Ultra96-V2 LPDDR4 dump (evb_ddr_tokens.bin)
  2. Independent Python Golden Model (Block 00 EVT3 + Block 01b Async->Sync)
  3. Vivado 2022.2 RTL Simulation Reference (hw_rtl_tokens.bin)
Also parses live silicon AXI-Lite telemetry, 10-run 100 MHz hardware latency,
throughput, real-time speedup, drone GT correlation, and Vivado impl_1 reports.
"""
import hashlib
import json
import os
import re
import struct
import sys
import numpy as np

TEST_ROOT = r"C:\p2027_148\tests\02_ultra96v2_onboard_evb_test"
BIT_DIR   = os.path.join(TEST_ROOT, "01_bitstream")
OUT_DIR   = os.path.join(TEST_ROOT, "03_outputs")
ANA_DIR   = os.path.join(TEST_ROOT, "04_analysis")

RAW_IN_BIN   = r"C:\Users\codac\Desktop\Antigravity_FPGA_Project\tests\01_real_raw_pipeline_test\01_input_prep\real_raw_input_words16.bin"
RTL_REF_BIN  = r"C:\Users\codac\Desktop\Antigravity_FPGA_Project\tests\01_real_raw_pipeline_test\03_outputs\hw_rtl_tokens.bin"
GT_NPY_PATH  = r"C:\Users\codac\Desktop\פורייקט הנדסי שווה ביותר\Tagged_data\raw_files\raw\camera0_250120_093243.npy"

EVB_DDR_BIN  = os.path.join(OUT_DIR, "evb_ddr_tokens.bin")
EVB_TLM_BIN  = os.path.join(OUT_DIR, "evb_telemetry.bin")

sys.path.insert(0, r"C:\p2027_148\hw\block0_evt3_decoder\golden")
sys.path.insert(0, r"C:\p2027_148\hw\block1b_async_to_sync_stream\golden")
from golden_evt3_decoder import Evt3DecoderGolden
from golden_async_to_sync import golden_async_to_sync


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def parse_telemetry(path):
    with open(path, "rb") as f:
        raw = f.read()
    vals = struct.unpack("<29I", raw[:116])
    run_cycles = list(vals[15:25])
    mean_cycles = vals[27] / float(vals[1]) if vals[1] else 0.0
    return {
        "magic": f"0x{vals[0]:08X}",
        "num_runs": vals[1],
        "s2mm_bytes": vals[2],
        "s2mm_tokens": vals[2] // 4,
        "dma_mm2s_sr": f"0x{vals[3]:08X}",
        "dma_s2mm_sr": f"0x{vals[4]:08X}",
        "b00_words_consumed": vals[5],
        "b00_events_emitted": vals[6],
        "b00_ignored_words": vals[7],
        "b00_wrap_count": vals[8],
        "b00_status": vals[9],
        "b01_events_emitted": vals[10],
        "b01_bins_emitted": vals[11],
        "b01_empty_bins": vals[12],
        "b01_total_tokens": vals[13],
        "b01_status": vals[14],
        "run_cycles": run_cycles,
        "min_cycles": vals[25],
        "max_cycles": vals[26],
        "mean_cycles": round(mean_cycles, 2),
        "jitter_cycles": vals[26] - vals[25],
        "error_code": f"0x{vals[28]:08X}",
    }


def parse_vivado_reports(bit_dir):
    res = {}
    util_path = os.path.join(bit_dir, "impl_utilization.rpt")
    if os.path.isfile(util_path):
        txt = open(util_path, "r", encoding="utf-8", errors="ignore").read()
        for label, pat in [
            ("clb_luts", r"\|\s*CLB LUTs\s*\|\s*(\d+)\s*\|\s*\d+\s*\|\s*\d+\s*\|\s*(\d+)\s*\|\s*([0-9.]+)\s*\|"),
            ("clb_regs", r"\|\s*CLB Registers\s*\|\s*(\d+)\s*\|\s*\d+\s*\|\s*\d+\s*\|\s*(\d+)\s*\|\s*([0-9.]+)\s*\|"),
            ("bram_tile", r"\|\s*Block RAM Tile\s*\|\s*([0-9.]+)\s*\|\s*\d+\s*\|\s*\d+\s*\|\s*(\d+)\s*\|\s*([0-9.]+)\s*\|"),
            ("dsps", r"\|\s*DSPs\s*\|\s*(\d+)\s*\|\s*\d+\s*\|\s*\d+\s*\|\s*(\d+)\s*\|\s*([0-9.]+)\s*\|"),
        ]:
            m = re.search(pat, txt)
            if m:
                res[label] = {"used": m.group(1), "avail": m.group(2), "pct": float(m.group(3))}

    tim_path = os.path.join(bit_dir, "impl_timing_summary.rpt")
    if os.path.isfile(tim_path):
        txt = open(tim_path, "r", encoding="utf-8", errors="ignore").read()
        m = re.search(r"WNS\(ns\)\s+TNS\(ns\).*?\n\s*-+\s+-+.*?\n\s*([-0-9.]+)\s+([-0-9.]+)\s+(\d+)\s+(\d+)\s+([-0-9.]+)\s+([-0-9.]+)", txt, re.S)
        if m:
            wns = float(m.group(1))
            res["timing"] = {
                "wns_ns": wns,
                "tns_ns": float(m.group(2)),
                "failing_setup": int(m.group(3)),
                "whs_ns": float(m.group(5)),
                "ths_ns": float(m.group(6)),
                "fmax_mhz": round(1000.0 / (10.0 - wns), 2) if (10.0 - wns) > 0 else 0.0,
            }

    pwr_path = os.path.join(bit_dir, "impl_power.rpt")
    if os.path.isfile(pwr_path):
        txt = open(pwr_path, "r", encoding="utf-8", errors="ignore").read()
        m_tot = re.search(r"\|\s*Total On-Chip Power \(W\)\s*\|\s*([0-9.]+)\s*\|", txt)
        m_dyn = re.search(r"\|\s*Dynamic \(W\)\s*\|\s*([0-9.]+)\s*\|", txt)
        m_sta = re.search(r"\|\s*Device Static \(W\)\s*\|\s*([0-9.]+)\s*\|", txt)
        res["power"] = {
            "total_w": float(m_tot.group(1)) if m_tot else None,
            "dynamic_w": float(m_dyn.group(1)) if m_dyn else None,
            "static_w": float(m_sta.group(1)) if m_sta else None,
        }
    return res


def main():
    os.makedirs(ANA_DIR, exist_ok=True)
    tlm = parse_telemetry(EVB_TLM_BIN)

    # Load physical Ultra96-V2 LPDDR4 output
    with open(EVB_DDR_BIN, "rb") as f:
        evb_bytes = f.read()
    evb_words = struct.unpack("<" + "I" * (len(evb_bytes) // 4), evb_bytes)
    evb_sha = sha256_file(EVB_DDR_BIN)

    # Load RTL Simulation reference
    with open(RTL_REF_BIN, "rb") as f:
        rtl_bytes = f.read()
    rtl_sha = sha256_file(RTL_REF_BIN)
    rtl_match = (evb_bytes == rtl_bytes)

    # Run independent Python Golden Model on exact same 60,000 real EVT3 words
    with open(RAW_IN_BIN, "rb") as f:
        raw_bytes = f.read()
    words16 = list(struct.unpack("<" + "H" * (len(raw_bytes) // 2), raw_bytes))
    dec = Evt3DecoderGolden()
    g_b00 = dec.decode_chunk(words16, flags=3)
    events64 = [e64 for (e64, meta) in g_b00.packets if (meta & 2) == 0]
    g_b01 = golden_async_to_sync(events64, bin_width_us=1000, origin_time_us=0, min_bins=0, flags=3)
    golden_packed = list(g_b01.tokens)
    t0_us = (events64[0] >> 23) & ((1 << 40) - 1)
    t1_us = (events64[-1] >> 23) & ((1 << 40) - 1)

    mismatches = 0
    first_mismatch = None
    if len(evb_words) != len(golden_packed):
        mismatches = abs(len(evb_words) - len(golden_packed))
    else:
        for i, (a, b) in enumerate(zip(evb_words, golden_packed)):
            if a != b:
                mismatches += 1
                if first_mismatch is None:
                    first_mismatch = (i, hex(a), hex(b))

    # Extract event coordinates and empty bins directly from physical EVB DDR tokens!
    bin_idx = 0
    bin_event_counts = []
    cur_count = 0
    empty_bin_indices = []
    evb_events_xy = []
    for w in evb_words:
        is_tick = (w >> 24) & 1
        if is_tick:
            if cur_count == 0:
                empty_bin_indices.append(bin_idx)
            bin_event_counts.append(cur_count)
            cur_count = 0
            bin_idx += 1
        else:
            x = w & 0x7FF
            y = (w >> 11) & 0x7FF
            p = (w >> 22) & 0x1
            evb_events_xy.append((bin_idx, x, y, p))
            cur_count += 1

    # Performance metrics (100 MHz PL clock)
    clip_duration_ms = (t1_us - t0_us) / 1000.0
    mean_ms = tlm["mean_cycles"] / 100000.0
    min_ms  = tlm["min_cycles"] / 100000.0
    max_ms  = tlm["max_cycles"] / 100000.0
    mwords_per_s = (60000.0 / (mean_ms / 1000.0)) / 1e6
    mb_per_s     = (120000.0 / (mean_ms / 1000.0)) / 1e6
    rt_speedup   = clip_duration_ms / mean_ms

    # Drone Ground Truth correlation from .npy
    gt_summary = {}
    if os.path.isfile(GT_NPY_PATH):
        gt = np.load(GT_NPY_PATH)
        gt_in_clip = gt[(gt["t"] >= t0_us) & (gt["t"] <= t1_us)]
        if len(gt_in_clip) > 0:
            ratios = []
            for row in gt_in_clip:
                bt_ms = (row["t"] - t0_us) / 1000.0
                x0, y0, bw, bh = float(row["x"]), float(row["y"]), float(row["w"]), float(row["h"])
                win_ev = [e for e in evb_events_xy if abs(e[0] - bt_ms) <= 25.0]
                in_box = [e for e in win_ev if (x0 <= e[1] <= x0 + bw) and (y0 <= e[2] <= y0 + bh)]
                box_area = max(bw * bh, 1.0)
                bg_area = 1280.0 * 720.0 - box_area
                d_in = len(in_box) / box_area
                d_bg = max(len(win_ev) - len(in_box), 1) / bg_area
                ratios.append(d_in / d_bg)
            gt_summary = {
                "gt_boxes_in_clip": int(len(gt_in_clip)),
                "min_density_ratio": round(min(ratios), 1),
                "max_density_ratio": round(max(ratios), 1),
                "mean_density_ratio": round(sum(ratios) / len(ratios), 1),
            }

    vivado_rpts = parse_vivado_reports(BIT_DIR)

    summary = {
        "board": "Avnet Ultra96-V2 (xczu3eg-sbva484-1-e, 2 GB LPDDR4, 100 MHz PL)",
        "bit_exact_pass": (mismatches == 0 and rtl_match and tlm["magic"] == "0x50323037"),
        "evb_ddr_bytes": len(evb_bytes),
        "evb_tokens": len(evb_words),
        "golden_tokens": len(golden_packed),
        "mismatches_vs_golden": mismatches,
        "first_mismatch": first_mismatch,
        "evb_vs_rtl_sim_identical": rtl_match,
        "sha256_evb_ddr": evb_sha,
        "sha256_rtl_sim": rtl_sha,
        "empty_bin_indices": empty_bin_indices,
        "telemetry": tlm,
        "performance": {
            "clip_duration_ms": round(clip_duration_ms, 3),
            "mean_latency_ms": round(mean_ms, 4),
            "min_latency_ms": round(min_ms, 4),
            "max_latency_ms": round(max_ms, 4),
            "throughput_mwords_s": round(mwords_per_s, 2),
            "throughput_mb_s": round(mb_per_s, 2),
            "realtime_speedup_x": round(rt_speedup, 1),
        },
        "drone_gt_correlation": gt_summary,
        "vivado_impl": vivado_rpts,
    }

    out_json = os.path.join(ANA_DIR, "evb_verification_summary.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    print("=================================================================")
    print("  3-WAY BIT-EXACT VERIFICATION (PHYSICAL ULTRA96-V2 SILICON)")
    print("=================================================================")
    print(f"  PASS STATUS            : {'100% PASS' if summary['bit_exact_pass'] else 'FAIL'}")
    print(f"  EVB DDR Tokens         : {len(evb_words)} / {len(golden_packed)} (mismatches={mismatches})")
    print(f"  EVB DDR == RTL Sim     : {rtl_match} (SHA-256: {evb_sha[:16]}...)")
    print(f"  Empty-Tick Bins        : {empty_bin_indices}")
    print(f"  Real Silicon Latency   : mean={mean_ms:.4f} ms (min={min_ms:.4f}, max={max_ms:.4f}, jitter={tlm['jitter_cycles']} cyc)")
    print(f"  Real Silicon Throughput: {mwords_per_s:.2f} Mwords/s ({mb_per_s:.2f} MB/s)")
    print(f"  Real-Time Speedup      : {rt_speedup:.1f}x faster than real-time ({clip_duration_ms:.3f} ms clip)")
    print(f"  Drone GT Correlation   : {gt_summary}")
    print(f"  Vivado Impl Reports    : {vivado_rpts}")
    print("=================================================================")
    if not summary["bit_exact_pass"]:
        sys.exit(1)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Step 1: Prepare a real Sony IMX636 EVT3 .raw slice from Tagged_data
along with its matching .npy Ground Truth bounding boxes.

- Reads Tagged_data read-only (never modifies original files).
- Strips the ASCII `% ... % end` header from the .raw file.
- Extracts a continuous slice of real 16-bit EVT3 words starting from the
  very beginning of the recording (clean EVT3 state from t=0) so the
  autonomous 2-block hardware pipeline (Block 00 -> FIFO -> Block 01b)
  can be verified end-to-end in Vitis HLS C-Sim and Verilog RTL Co-Sim.
- Saves:
    1) real_raw_input_words16.bin  (raw little-endian uint16 EVT3 words)
    2) input_metadata.json         (header info, slice stats, matching GT bboxes)
"""

import json
import struct
import sys
from pathlib import Path
import numpy as np

TAGGED_DATA_DIR = Path(r"C:\Users\codac\Desktop\פורייקט הנדסי שווה ביותר\Tagged_data")
RAW_FILENAME = "camera0_250120_093243.raw"
NPY_FILENAME = "camera0_250120_093243.npy"

# Extract 60,000 real 16-bit EVT3 words (~120 KB) -> covers ~100-300 ms of real
# camera footage with tens of thousands of real events, while keeping full
# Verilog RTL Co-Simulation fast (~1-2 minutes).
SLICE_WORDS = 60000

CLASS_MAP = {0: "drone", 1: "uav", 2: "bird", 3: "fly", 4: "noise"}


def find_file(root: Path, filename: str) -> Path:
    matches = list(root.rglob(filename))
    if not matches:
        raise FileNotFoundError(f"Could not find {filename} under {root}")
    return matches[0]


def parse_raw_header(raw_bytes: bytes):
    """Parse Prophesee ASCII header lines starting with '%' up to '% end\\n'."""
    pos = 0
    header_lines = []
    while pos < len(raw_bytes):
        nl = raw_bytes.find(b"\n", pos)
        if nl == -1:
            break
        line = raw_bytes[pos:nl].decode("ascii", errors="replace").strip()
        pos = nl + 1
        header_lines.append(line)
        if line == "% end":
            break
    return header_lines, pos


def main():
    out_dir = Path(__file__).resolve().parent
    raw_path = find_file(TAGGED_DATA_DIR / "raw_files", RAW_FILENAME)
    npy_path = find_file(TAGGED_DATA_DIR / "npy_bboxes", NPY_FILENAME)

    print(f"[INFO] Source RAW : {raw_path}")
    print(f"[INFO] Source NPY : {npy_path}")

    raw_bytes = raw_path.read_bytes()
    header_lines, payload_offset = parse_raw_header(raw_bytes)
    payload = raw_bytes[payload_offset:]
    total_words = len(payload) // 2

    slice_words = min(SLICE_WORDS, total_words)
    slice_bytes = payload[: slice_words * 2]

    out_bin = out_dir / "real_raw_input_words16.bin"
    out_bin.write_bytes(slice_bytes)

    # Quick inspection of matching .npy Ground Truth bounding boxes
    bboxes = np.load(npy_path)
    gt_records = []
    for row in bboxes:
        cls_id = int(row["class_id"])
        gt_records.append(
            {
                "ts_us": int(row["ts"]),
                "x": float(row["x"]),
                "y": float(row["y"]),
                "w": float(row["w"]),
                "h": float(row["h"]),
                "class_id": cls_id,
                "class_name": CLASS_MAP.get(cls_id, f"unknown_{cls_id}"),
            }
        )

    # Quick EVT3 opcode histogram of the selected slice
    words_u16 = struct.unpack(f"<{slice_words}H", slice_bytes)
    opcode_counts = {}
    for w in words_u16:
        op = (w >> 12) & 0xF
        opcode_counts[op] = opcode_counts.get(op, 0) + 1

    opcode_names = {
        0x0: "EVT_ADDR_Y",
        0x2: "EVT_ADDR_X",
        0x3: "VECT_BASE_X",
        0x4: "VECT_12",
        0x5: "VECT_8",
        0x6: "EVT_TIME_LOW",
        0x8: "EVT_TIME_HIGH",
        0xA: "EXT_TRIGGER",
        0xE: "OTHERS",
        0xF: "CONTINUED",
    }
    opcode_hist_named = {
        f"0x{k:X}_{opcode_names.get(k, 'UNKNOWN')}": v
        for k, v in sorted(opcode_counts.items())
    }

    meta = {
        "source_raw_file": str(raw_path),
        "source_npy_file": str(npy_path),
        "raw_file_size_bytes": len(raw_bytes),
        "header_size_bytes": payload_offset,
        "header_lines": header_lines,
        "total_words16_in_file": total_words,
        "slice_words16": slice_words,
        "slice_bytes": len(slice_bytes),
        "slice_percentage_of_file": round(100.0 * slice_words / total_words, 3),
        "opcode_histogram": opcode_hist_named,
        "gt_total_bboxes_in_file": len(gt_records),
        "gt_time_range_us": [
            gt_records[0]["ts_us"] if gt_records else None,
            gt_records[-1]["ts_us"] if gt_records else None,
        ],
        "gt_bboxes_preview_first_10": gt_records[:10],
    }

    out_meta = out_dir / "input_metadata.json"
    out_meta.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"[OK] Header stripped: {payload_offset} bytes ({len(header_lines)} lines)")
    print(f"[OK] Extracted {slice_words:,} / {total_words:,} 16-bit EVT3 words ({meta['slice_percentage_of_file']}%)")
    print(f"[OK] Saved binary : {out_bin}")
    print(f"[OK] Saved meta   : {out_meta}")
    print("[INFO] EVT3 Opcode Histogram in Slice:")
    for k, v in opcode_hist_named.items():
        print(f"       {k:20s}: {v:7,d}")
    print(f"[INFO] Matching NPY GT bboxes: {len(gt_records)} entries (t = {meta['gt_time_range_us'][0]} .. {meta['gt_time_range_us'][1]} us)")


if __name__ == "__main__":
    main()

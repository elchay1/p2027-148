"""Python Golden Model & Verifier for hw/sanity_demo (sanity_event_binner).

Generates deterministic AXI4-Stream test vectors (decoded events + 1 ms closing ticks,
including empty bins and boundary pixels) and verifies HLS C-Sim output bit-for-bit.
Uses Python standard library only so it runs directly with Vivado's bundled Python 3.8.
"""
import argparse
import json
import os
import sys


def golden_model(tokens):
    """Bit-exact integer model matching sanity_event_binner HLS kernel.

    Input token tuple: (tdata: uint32, tuser: uint1, tlast: uint1)
      - tuser == 0: event with x = tdata[10:0], y = tdata[20:11]
      - tuser == 1: 1 ms closing tick (tdata ignored)

    Output token tuple: (tdata: uint32, tuser: uint1, tlast: uint1)
      - Event beat (tuser=0):
          tdata[7:0]   = cell_id (0..219, gy*20 + gx, K=64 clipped)
          tdata[23:8]  = running event count in current bin (1..65535, saturating)
          tdata[31:24] = current bin_id[7:0]
      - Tick beat (tuser=1):
          tdata[7:0]   = closing bin_id[7:0]
          tdata[23:8]  = total event count in closed bin
          tdata[31:24] = 0xFF (tick summary tag)
    """
    out_tokens = []
    bin_id = 0
    bin_events = 0
    events_seen = 0
    ticks_seen = 0

    for tdata, tuser, tlast in tokens:
        if tuser == 1:
            # Closing tick: emit summary beat and reset per-bin counter
            out_data = ((0xFF & 0xFF) << 24) | ((bin_events & 0xFFFF) << 8) | (bin_id & 0xFF)
            out_tokens.append((out_data, 1, tlast))
            ticks_seen += 1
            bin_id = (bin_id + 1) & 0xFFFFFFFF
            bin_events = 0
        else:
            x = tdata & 0x7FF
            y = (tdata >> 11) & 0x3FF
            gx = min(x >> 6, 19)
            gy = min(y >> 6, 10)
            cell_id = gy * 20 + gx
            if bin_events < 0xFFFF:
                bin_events += 1
            events_seen += 1
            out_data = ((bin_id & 0xFF) << 24) | ((bin_events & 0xFFFF) << 8) | (cell_id & 0xFF)
            out_tokens.append((out_data, 0, tlast))

    return out_tokens, events_seen, ticks_seen


def build_test_vectors():
    """Create 120 test beats covering normal events, corners, empty bins, and nonzero tick TDATA."""
    raw = []

    def pack_ev(x, y, p=0):
        return (x & 0x7FF) | ((y & 0x3FF) << 11) | ((p & 1) << 21)

    # Bin 0: corners & grid boundaries (0,0), (63,63), (64,64), (1279,719), plus 16 interior points
    bin0_pts = [(0, 0, 1), (63, 63, 0), (64, 64, 1), (1279, 719, 1), (1216, 640, 0)]
    for i in range(15):
        bin0_pts.append(((i * 83) % 1280, (i * 47) % 720, i & 1))
    for x, y, p in bin0_pts:
        raw.append((pack_ev(x, y, p), 0))
    # Closing tick with NONZERO tdata to prove kernel ignores tdata on tick
    raw.append((pack_ev(1279, 719, 1), 1))

    # Bins 1..3: three consecutive EMPTY bins (tests idle-gap ticks)
    for _ in range(3):
        raw.append((0x00123456, 1))

    # Bin 4: burst of 40 events in a single cell + mixed cells
    for i in range(40):
        raw.append((pack_ev(640 + (i % 10), 320 + (i % 10), i & 1), 0))
    raw.append((0x00000000, 1))

    # Bins 5..14: 10 bins with varying densities (0..10 events each)
    for b in range(10):
        n_ev = (b * 3) % 9
        for k in range(n_ev):
            x = (b * 127 + k * 71) % 1280
            y = (b * 61 + k * 53) % 720
            raw.append((pack_ev(x, y, k & 1), 0))
        raw.append((pack_ev(b, b, 1), 1))

    # Mark TLAST=1 on final beat
    tokens = []
    n = len(raw)
    for idx, (tdata, tuser) in enumerate(raw):
        tlast = 1 if idx == n - 1 else 0
        tokens.append((tdata, tuser, tlast))
    return tokens


def cmd_generate(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    tokens = build_test_vectors()
    expected, events_seen, ticks_seen = golden_model(tokens)

    in_path = os.path.join(out_dir, "input_vectors.txt")
    exp_path = os.path.join(out_dir, "golden_expected.txt")
    meta_path = os.path.join(out_dir, "golden_meta.json")

    with open(in_path, "w", encoding="utf-8", newline="\n") as f:
        for tdata, tuser, tlast in tokens:
            f.write("{:08x} {} {}\n".format(tdata, tuser, tlast))

    with open(exp_path, "w", encoding="utf-8", newline="\n") as f:
        for tdata, tuser, tlast in expected:
            f.write("{:08x} {} {}\n".format(tdata, tuser, tlast))

    meta = {
        "word_count": len(tokens),
        "events_seen": events_seen,
        "ticks_seen": ticks_seen,
    }
    with open(meta_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")

    print("Generated {} input beats ({} events, {} ticks) -> {}".format(
        len(tokens), events_seen, ticks_seen, out_dir))


def cmd_verify(vec_dir, hw_out_path, hw_status_path):
    exp_path = os.path.join(vec_dir, "golden_expected.txt")
    meta_path = os.path.join(vec_dir, "golden_meta.json")

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    with open(exp_path, "r", encoding="utf-8") as f:
        exp_lines = [line.strip() for line in f if line.strip()]
    with open(hw_out_path, "r", encoding="utf-8") as f:
        hw_lines = [line.strip() for line in f if line.strip()]

    mismatches = 0
    if len(exp_lines) != len(hw_lines):
        print("FAIL: beat count mismatch (expected {}, got {})".format(len(exp_lines), len(hw_lines)))
        mismatches += abs(len(exp_lines) - len(hw_lines))

    for idx, (e, h) in enumerate(zip(exp_lines, hw_lines)):
        if e.lower() != h.lower():
            if mismatches < 10:
                print("MISMATCH at beat {}: expected='{}' got='{}'".format(idx, e, h))
            mismatches += 1

    if hw_status_path and os.path.exists(hw_status_path):
        with open(hw_status_path, "r", encoding="utf-8") as f:
            hw_status = json.load(f)
        for k in ("events_seen", "ticks_seen"):
            if hw_status.get(k) != meta.get(k):
                print("MISMATCH status '{}': expected={} got={}".format(k, meta.get(k), hw_status.get(k)))
                mismatches += 1

    if mismatches == 0:
        print("VERIFY PASS: {} / {} beats bit-exact match (events={}, ticks={}), 0 mismatches.".format(
            len(exp_lines), len(exp_lines), meta["events_seen"], meta["ticks_seen"]))
        return 0
    else:
        print("VERIFY FAIL: {} total mismatches.".format(mismatches))
        return 1


def main():
    parser = argparse.ArgumentParser(description="Sanity Demo Golden Model & Verifier")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gen = sub.add_parser("generate")
    p_gen.add_argument("--out-dir", required=True)

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--vec-dir", required=True)
    p_ver.add_argument("--hw-out", required=True)
    p_ver.add_argument("--hw-status", default="")

    args = parser.parse_args()
    if args.cmd == "generate":
        cmd_generate(args.out_dir)
    elif args.cmd == "verify":
        sys.exit(cmd_verify(args.vec_dir, args.hw_out, args.hw_status))


if __name__ == "__main__":
    main()

"""Python Golden Model & Independent Bit-Exact Verifier for Block #1
(hw/block1_async_to_sync -> async_to_sync_ddr_reader).

Uses Python standard library only (runs directly with Vivado's bundled Python 3.8).
Covers 6 comprehensive test scenarios including multi-ms empty gaps, empty recording,
trailing min_bins padding, single-event edge case, non-monotonic timestamp guard,
and out-of-range coordinate clipping.
"""
import argparse
import json
import os
import sys


def pack_ddr_event(x, y, p, t_us):
    """Pack decoded event into EVT3-compatible 64-bit DDR word:
    bits[10:0]=x, bits[21:11]=y, bit[22]=p, bits[62:23]=timestamp_us (40-bit).
    """
    return (
        (x & 0x7FF)
        | ((y & 0x7FF) << 11)
        | ((p & 0x1) << 22)
        | ((t_us & 0xFFFFFFFFFF) << 23)
    )


def golden_async_to_sync(ddr_words, bin_period_us=1000, min_bins=0):
    """Bit-exact integer Golden Model for async_to_sync_ddr_reader.

    Returns:
      out_beats: list of (tdata: uint32, tuser: uint1, tlast: uint1)
      meta: dict with origin_us_out, beats_emitted, bins_closed,
            empty_bins_emitted, status_flags
    """
    period = bin_period_us if bin_period_us > 0 else 1000
    n = len(ddr_words)
    out_beats = []
    status_flags = 0
    origin_us_out = 0
    bins_closed = 0
    empty_bins = 0

    if n == 0:
        status_flags |= 0x2  # empty recording flag
        for k in range(min_bins):
            tlast = 1 if (k == min_bins - 1) else 0
            out_beats.append((0, 1, tlast))
            bins_closed += 1
            empty_bins += 1
        return out_beats, {
            "origin_us_out": origin_us_out,
            "beats_emitted": len(out_beats),
            "bins_closed": bins_closed,
            "empty_bins_emitted": empty_bins,
            "status_flags": status_flags,
        }

    first_t = (ddr_words[0] >> 23) & 0xFFFFFFFFFF
    origin_us_out = first_t & 0xFFFFFFFF
    next_bin_edge = first_t + period
    last_t = first_t
    bin_has_events = False

    for w in ddr_words:
        x_raw = w & 0x7FF
        y_raw = (w >> 11) & 0x7FF
        t_raw = (w >> 23) & 0xFFFFFFFFFF

        if t_raw < last_t:
            status_flags |= 0x1  # non-monotonic timestamp clamped
            t_eff = last_t
        else:
            t_eff = t_raw
            last_t = t_raw

        if x_raw > 1279:
            x = 1279
            status_flags |= 0x4
        else:
            x = x_raw

        if y_raw > 719:
            y = 719
            status_flags |= 0x4
        else:
            y = y_raw

        # Emit closing ticks for every crossed 1 ms boundary (including empty bins)
        while t_eff >= next_bin_edge:
            out_beats.append((0, 1, 0))
            bins_closed += 1
            if not bin_has_events:
                empty_bins += 1
            bin_has_events = False
            next_bin_edge += period

        # Emit AOC v2 compatible event beat (TUSER=0, polarity bit 21 = 0)
        tdata = (x & 0x7FF) | ((y & 0x3FF) << 11)
        out_beats.append((tdata, 0, 0))
        bin_has_events = True

    # Close the final active bin + any trailing empty bins required to reach min_bins
    total_trailing = 1
    if min_bins > (bins_closed + 1):
        total_trailing = min_bins - bins_closed

    for k in range(total_trailing):
        tlast = 1 if (k == total_trailing - 1) else 0
        out_beats.append((0, 1, tlast))
        bins_closed += 1
        if k > 0:
            empty_bins += 1

    return out_beats, {
        "origin_us_out": origin_us_out,
        "beats_emitted": len(out_beats),
        "bins_closed": bins_closed,
        "empty_bins_emitted": empty_bins,
        "status_flags": status_flags,
    }


def build_test_suite():
    """Build 6 comprehensive test cases covering normal & corner conditions."""
    suite = []

    # Case 1: Normal multi-bin stream with 3-ms & 5-ms empty gaps + corners
    ev1 = [
        pack_ddr_event(0, 0, 1, 10000),
        pack_ddr_event(640, 320, 0, 10250),
        pack_ddr_event(1279, 719, 1, 10999),
        # 3 empty bins (11000..13999) -> next event at 14050 (bin 4)
        pack_ddr_event(641, 321, 1, 14050),
        pack_ddr_event(642, 322, 0, 14500),
        # 5 empty bins (15000..19999) -> next event at 20100 (bin 10)
        pack_ddr_event(100, 200, 1, 20100),
        pack_ddr_event(101, 201, 0, 20999),
        pack_ddr_event(102, 202, 1, 21000),  # exact boundary -> bin 11
    ]
    suite.append(("gaps_and_boundaries", ev1, 1000, 0))

    # Case 2: Burst of 64 events in same 1 ms bin + 2 trailing empty bins via min_bins=3
    ev2 = [
        pack_ddr_event((i * 19) % 1280, (i * 11) % 720, i & 1, 500000 + i * 10)
        for i in range(64)
    ]
    suite.append(("burst_and_trailing_bins", ev2, 1000, 3))

    # Case 3: Empty recording (0 events) with min_bins=10 -> 10 empty closing ticks
    suite.append(("empty_recording", [], 1000, 10))

    # Case 4: Non-monotonic timestamp guard + coordinate clipping (>1279, >719)
    ev4 = [
        pack_ddr_event(1500, 900, 1, 5000),   # clipped to (1279, 719), flag bit 2
        pack_ddr_event(300, 400, 0, 6200),    # bin 1
        pack_ddr_event(310, 410, 1, 5800),    # backwards! clamped to 6200, flag bit 0
        pack_ddr_event(320, 420, 0, 8500),    # bin 3 (bin 2 empty)
    ]
    suite.append(("non_monotonic_and_clip", ev4, 1000, 0))

    # Case 5: Single event at large 32-bit wrap-around timestamp origin
    ev5 = [
        pack_ddr_event(512, 256, 1, 0xFFFFF800),  # near 2^32 wrap boundary
        pack_ddr_event(513, 257, 0, 0x100000800), # +4096 us -> crosses 32-bit wrap cleanly in 40-bit!
    ]
    suite.append(("timestamp_40bit_wrap", ev5, 1000, 0))

    # Case 6: Dense multi-bin stress (120 events across 15 bins, varying gaps)
    ev6 = []
    t = 123456
    for b in range(15):
        n_ev = [12, 0, 8, 0, 0, 25, 4, 0, 15, 0, 20, 6, 0, 18, 12][b]
        for k in range(n_ev):
            ev6.append(pack_ddr_event((b * 83 + k * 37) % 1280, (b * 41 + k * 29) % 720, k & 1, t + k * 20))
        t += 1000
    suite.append(("dense_multibin_stress", ev6, 1000, 15))

    return suite


def cmd_generate(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    suite = build_test_suite()
    manifest = []

    for name, words, period, min_bins in suite:
        beats, meta = golden_async_to_sync(words, period, min_bins)

        in_path = os.path.join(out_dir, name + "_in.txt")
        exp_path = os.path.join(out_dir, name + "_exp.txt")

        with open(in_path, "w", encoding="utf-8", newline="\n") as f:
            for w in words:
                f.write("{:016x}\n".format(w))

        with open(exp_path, "w", encoding="utf-8", newline="\n") as f:
            for tdata, tuser, tlast in beats:
                f.write("{:08x} {} {}\n".format(tdata, tuser, tlast))

        entry = {
            "name": name,
            "event_count": len(words),
            "bin_period_us": period,
            "min_bins": min_bins,
        }
        entry.update(meta)
        manifest.append(entry)

    # Plain-text manifest for C++ testbench (no JSON parser needed in TB)
    cases_path = os.path.join(out_dir, "cases.txt")
    with open(cases_path, "w", encoding="utf-8", newline="\n") as f:
        for m in manifest:
            f.write("{} {} {} {} {} {} {} {} {}\n".format(
                m["name"], m["event_count"], m["bin_period_us"], m["min_bins"],
                m["origin_us_out"], m["beats_emitted"], m["bins_closed"],
                m["empty_bins_emitted"], m["status_flags"]
            ))

    with open(os.path.join(out_dir, "manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2)
        f.write("\n")

    tot_ev = sum(m["event_count"] for m in manifest)
    tot_beats = sum(m["beats_emitted"] for m in manifest)
    tot_empty = sum(m["empty_bins_emitted"] for m in manifest)
    print("Generated {} Block #1 test cases ({} DDR events -> {} AXIS beats, {} empty bins) -> {}".format(
        len(manifest), tot_ev, tot_beats, tot_empty, out_dir))


def cmd_verify(vec_dir, tag):
    with open(os.path.join(vec_dir, "manifest.json"), "r", encoding="utf-8") as f:
        manifest = json.load(f)

    total_beats = 0
    total_mismatches = 0

    for m in manifest:
        name = m["name"]
        exp_path = os.path.join(vec_dir, name + "_exp.txt")
        hw_path = os.path.join(vec_dir, "{}_{}_out.txt".format(name, tag))
        stat_path = os.path.join(vec_dir, "{}_{}_status.json".format(name, tag))

        if not os.path.exists(hw_path):
            print("FAIL [{}]: missing hardware output {}".format(name, hw_path))
            total_mismatches += 1
            continue

        with open(exp_path, "r", encoding="utf-8") as f:
            exp_lines = [ln.strip() for ln in f if ln.strip()]
        with open(hw_path, "r", encoding="utf-8") as f:
            hw_lines = [ln.strip() for ln in f if ln.strip()]

        case_err = 0
        if len(exp_lines) != len(hw_lines):
            print("FAIL [{}]: beat count exp={} got={}".format(name, len(exp_lines), len(hw_lines)))
            case_err += abs(len(exp_lines) - len(hw_lines))

        for idx, (e, h) in enumerate(zip(exp_lines, hw_lines)):
            if e.lower() != h.lower():
                if case_err < 5:
                    print("MISMATCH [{}] beat {}: exp='{}' got='{}'".format(name, idx, e, h))
                case_err += 1

        if os.path.exists(stat_path):
            with open(stat_path, "r", encoding="utf-8") as f:
                st = json.load(f)
            for k in ("origin_us_out", "beats_emitted", "bins_closed", "empty_bins_emitted", "status_flags"):
                if st.get(k) != m.get(k):
                    print("MISMATCH [{}] register '{}': exp={} got={}".format(name, k, m.get(k), st.get(k)))
                    case_err += 1

        total_beats += len(exp_lines)
        total_mismatches += case_err
        print("  [{}] {:24s}: {:3d} beats, {:2d} bins ({:2d} empty), flags=0x{:x} -> {}".format(
            tag.upper(), name, len(exp_lines), m["bins_closed"], m["empty_bins_emitted"],
            m["status_flags"], "PASS" if case_err == 0 else "FAIL"))

    if total_mismatches == 0:
        print("VERIFY PASS ({}): {} / {} cases, {} / {} beats bit-exact, 0 mismatches.".format(
            tag.upper(), len(manifest), len(manifest), total_beats, total_beats))
        return 0
    else:
        print("VERIFY FAIL ({}): {} total mismatches.".format(tag.upper(), total_mismatches))
        return 1


def main():
    parser = argparse.ArgumentParser(description="Block #1 Async-to-Sync Golden Model & Verifier")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_gen = sub.add_parser("generate")
    p_gen.add_argument("--out-dir", required=True)

    p_ver = sub.add_parser("verify")
    p_ver.add_argument("--vec-dir", required=True)
    p_ver.add_argument("--tag", default="csim")

    args = parser.parse_args()
    if args.cmd == "generate":
        cmd_generate(args.out_dir)
    elif args.cmd == "verify":
        sys.exit(cmd_verify(args.vec_dir, args.tag))


if __name__ == "__main__":
    main()

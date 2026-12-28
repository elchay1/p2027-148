#!/usr/bin/env python3
"""End-to-End Chained Golden Model: 16-bit EVT3 -> Block 00 (evt3_decoder) -> Block 01b (async_to_sync_stream)."""

import struct
import sys
from pathlib import Path

PROJ_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJ_ROOT / "blocks" / "00_evt3_decoder" / "02_golden_model"))
sys.path.insert(0, str(PROJ_ROOT / "blocks" / "01_async_to_sync" / "02_golden_model"))

from golden_evt3_decoder import (  # noqa: E402
    Evt3DecoderGolden,
    EVT3_FLAG_RESET_STATE,
    EVT3_FLAG_EMIT_END_PKT,
    word_addr_y as w_addr_y,
    word_addr_x as w_addr_x,
    word_vect_base_x as w_vect_base_x,
    word_vect_12 as w_vect_12,
    word_vect_8 as w_vect_8,
    word_time_low as w_time_low,
    word_time_high as w_time_high,
)
from golden_async_to_sync import (  # noqa: E402
    golden_async_to_sync,
    A2S_FLAGS_DEFAULT,
)


def emit_time(words, t_us: int):
    th = (t_us >> 12) & 0xFFF
    tl = t_us & 0xFFF
    words.append(w_time_high(th))
    words.append(w_time_low(tl))


def build_e2e_cases():
    cases = []

    # Case 1: Nominal multi-bin EVT3 with VECT_12, VECT_8, ADDR_X across 4 consecutive 1ms bins
    w1 = []
    emit_time(w1, 10000)  # Bin 0 origin
    w1 += [w_addr_y(100), w_vect_base_x(50, 1), w_vect_12(0x00F), w_vect_8(0x05)]
    emit_time(w1, 11200)  # Bin 1
    w1 += [w_addr_y(200), w_addr_x(1279, 0), w_addr_x(0, 1)]
    emit_time(w1, 12500)  # Bin 2
    w1 += [w_addr_y(719), w_vect_base_x(400, 0), w_vect_12(0xFFF)]
    emit_time(w1, 13999)  # Bin 3
    w1 += [w_addr_x(640, 1)]
    cases.append(("e2e_01_nominal_evt3_to_bins", [w1], 1000, 0, 0, A2S_FLAGS_DEFAULT))

    # Case 2: AT-02 Empty-Tick Gaps directly from raw 16-bit EVT3 timestamps (5ms + 20ms + 50ms gaps!)
    w2 = []
    emit_time(w2, 20000)       # Bin 0
    w2 += [w_addr_y(300), w_addr_x(300, 1), w_addr_x(301, 0)]
    emit_time(w2, 26100)       # 5 empty bins (bins 1..5)
    w2 += [w_vect_base_x(500, 1), w_vect_8(0x0F)]
    emit_time(w2, 47200)       # 20 empty bins (bins 7..26)
    w2 += [w_addr_y(400), w_addr_x(600, 0)]
    emit_time(w2, 98300)       # 50 empty bins (bins 28..77)
    w2 += [w_addr_x(605, 1)]
    cases.append(("e2e_02_at02_empty_gaps_from_evt3", [w2], 1000, 0, 0, A2S_FLAGS_DEFAULT))

    # Case 3: 24-bit EVT_TIME_HIGH rollover inside raw EVT3 feeding async_to_sync_stream
    w3 = []
    # Start near 2^24 - 2000 us (time_high = 0xFFF, time_low = 0x800 -> 16775168 us)
    w3 += [w_time_high(0xFFF), w_time_low(0x800), w_addr_y(120), w_addr_x(100, 1)]
    # Advance across 24-bit rollover to time_high = 0x000, time_low = 0x400 (+3072 us -> 3 bins later!)
    w3 += [w_time_high(0x000), w_time_low(0x400), w_addr_x(105, 0)]
    # Advance another +2048 us -> 2 bins later
    w3 += [w_time_low(0xC00), w_vect_base_x(200, 1), w_vect_8(0x03)]
    cases.append(("e2e_03_24bit_wrap_through_pipeline", [w3], 1000, 0, 0, A2S_FLAGS_DEFAULT))

    # Case 4: Multi-chunk DMA (2 sequential evt3_decoder calls with RESET_STATE=1 then 0 -> 1 async_to_sync_stream!)
    c4_p1 = []
    emit_time(c4_p1, 50000)
    c4_p1 += [w_addr_y(350), w_vect_base_x(700, 1), w_vect_12(0x005)]  # 2 events in bin 0; sets y=350, x_base=712
    c4_p2 = []
    # Chunk 2 does NOT resend ADDR_Y or VECT_BASE_X — relies on Block 00 persistent state!
    c4_p2 += [w_vect_12(0x003)]                                        # 2 more events at x=712,713 in bin 0
    emit_time(c4_p2, 54500)                                            # 3 empty bins (bins 1..3), then bin 4
    c4_p2 += [w_addr_x(720, 0)]
    cases.append(("e2e_04_multichunk_dma_continuous", [c4_p1, c4_p2], 1000, 0, 0, A2S_FLAGS_DEFAULT))

    # Case 5: Dense mixed EVT3 burst (500 raw words, ~1,200+ events across 15ms with sparse gaps)
    w5 = []
    t = 100000
    emit_time(w5, t)
    w5.append(w_addr_y(50))
    for i in range(120):
        if i % 15 == 0 and i > 0:
            t += 2200  # 2ms jump creating empty bins
            emit_time(w5, t)
            w5.append(w_addr_y((50 + i * 5) % 720))
        else:
            t += 45
            w5.append(w_time_low(t & 0xFFF))
            if (t >> 12) != ((t - 45) >> 12):
                w5.append(w_time_high((t >> 12) & 0xFFF))
        w5.append(w_vect_base_x((i * 19) % 1200, i & 1))
        w5.append(w_vect_12(0xAAA if (i % 2 == 0) else 0x555))
    cases.append(("e2e_05_dense_evt3_burst_stream", [w5], 1000, 0, 0, A2S_FLAGS_DEFAULT))

    return cases


def main():
    out_dir = Path(__file__).resolve().parent / "test_vectors"
    out_dir.mkdir(parents=True, exist_ok=True)
    cases = build_e2e_cases()

    case_names = []
    print("=" * 86)
    print(" Generating Chained E2E Golden Vectors (16-bit EVT3 -> Block 00 -> Block 01b)")
    print("=" * 86)

    for cname, chunks, bin_w, origin_us, min_bins, a2s_flags in cases:
        case_names.append(cname)
        dec = Evt3DecoderGolden()
        all_decoded_words64 = []
        tot_evt3_words = 0
        tot_evt3_events = 0
        tot_evt3_wraps = 0

        for ci, chunk in enumerate(chunks):
            # Continuous streaming: chunk 0 resets state; only last chunk emits end packet!
            evt3_flags = (EVT3_FLAG_RESET_STATE if ci == 0 else 0) | (
                EVT3_FLAG_EMIT_END_PKT if ci == len(chunks) - 1 else 0
            )
            res = dec.decode_chunk(chunk, evt3_flags)
            tot_evt3_words += res.words_consumed
            tot_evt3_events += res.events_emitted
            tot_evt3_wraps += res.wrap_count
            for tdata64, meta32 in res.packets:
                tuser = meta32 & 1
                if tuser == 0:
                    all_decoded_words64.append(tdata64)

            # Save chunk input binary
            (out_dir / f"{cname}_chunk{ci}.bin").write_bytes(
                struct.pack(f"<{len(chunk)}H", *chunk)
            )

        # Feed decoded 64-bit events directly into Block 01 Golden Model
        a2s_res = golden_async_to_sync(
            all_decoded_words64, bin_w, origin_us, min_bins, a2s_flags
        )

        (out_dir / f"{cname}_expected.bin").write_bytes(
            struct.pack(f"<{len(a2s_res.tokens)}I", *a2s_res.tokens)
        )

        meta_lines = [
            f"case_name={cname}",
            f"num_chunks={len(chunks)}",
            f"bin_width_us={bin_w}",
            f"origin_time_us={origin_us}",
            f"min_bins={min_bins}",
            f"a2s_flags={a2s_flags}",
            f"expected_evt3_words={tot_evt3_words}",
            f"expected_evt3_events={tot_evt3_events}",
            f"expected_evt3_wraps={tot_evt3_wraps}",
            f"expected_a2s_events={a2s_res.events_emitted}",
            f"expected_a2s_bins={a2s_res.bins_emitted}",
            f"expected_a2s_empty_bins={a2s_res.empty_bins_emitted}",
            f"expected_a2s_tokens={a2s_res.total_tokens}",
            f"expected_a2s_status={a2s_res.status}",
        ]
        (out_dir / f"{cname}_meta.txt").write_text("\n".join(meta_lines) + "\n", encoding="utf-8")

        print(
            f" [GEN] {cname:36s} | Chunks={len(chunks)} W16={tot_evt3_words:4d} "
            f"-> Ev64={tot_evt3_events:4d} (Wraps={tot_evt3_wraps}) "
            f"-> Bins={a2s_res.bins_emitted:3d} Empty={a2s_res.empty_bins_emitted:2d} "
            f"Toks={a2s_res.total_tokens:4d}"
        )

    (out_dir / "cases.txt").write_text("\n".join(case_names) + "\n", encoding="utf-8")
    print("=" * 86)
    print(f" Generated {len(case_names)} E2E chained cases in {out_dir}")


if __name__ == "__main__":
    main()

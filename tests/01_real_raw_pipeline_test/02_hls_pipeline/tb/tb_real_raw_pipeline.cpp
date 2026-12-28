#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <string>
#include <vector>

#include "evt3_a2s_pipeline.h"

static const char *INPUT_BIN_PATH =
    "C:/Users/codac/Desktop/Antigravity_FPGA_Project/tests/01_real_raw_pipeline_test/01_input_prep/real_raw_input_words16.bin";
static const char *OUTPUT_BIN_PATH =
    "C:/Users/codac/Desktop/Antigravity_FPGA_Project/tests/01_real_raw_pipeline_test/03_outputs/hw_pipeline_tokens.bin";
static const char *OUTPUT_TEL_PATH =
    "C:/Users/codac/Desktop/Antigravity_FPGA_Project/tests/01_real_raw_pipeline_test/03_outputs/hw_pipeline_telemetry.txt";

int main() {
    std::cout << "=====================================================================\n";
    std::cout << " Autonomous 2-Block Pipeline Test on Real Tagged_data EVT3 Recording \n";
    std::cout << " Block 00 (evt3_decoder) -> FIFO(512) -> Block 01b (async_to_sync)   \n";
    std::cout << "=====================================================================\n";

    /* 1. Load raw 16-bit EVT3 words from prepared binary file */
    std::ifstream fin(INPUT_BIN_PATH, std::ios::binary | std::ios::ate);
    if (!fin) {
        std::cerr << "[ERROR] Cannot open input file: " << INPUT_BIN_PATH << "\n";
        return 1;
    }
    std::streamsize file_bytes = fin.tellg();
    fin.seekg(0, std::ios::beg);
    if (file_bytes <= 0 || (file_bytes % 2) != 0) {
        std::cerr << "[ERROR] Invalid input binary size: " << file_bytes << " bytes\n";
        return 1;
    }
    size_t num_words = static_cast<size_t>(file_bytes / 2);
    std::vector<uint16_t> words16(num_words);
    fin.read(reinterpret_cast<char *>(words16.data()), file_bytes);
    fin.close();

    std::cout << "[TB] Loaded " << num_words << " raw 16-bit EVT3 words (" << file_bytes << " bytes).\n";

    /* 2. Feed raw 16-bit EVT3 stream into Block 00 input (simulating AXI DMA MM2S) */
    hls::stream<axis_evt3_word_t> s_axis_words("s_axis_words");
    hls::stream<axis_aoc_out_t>   m_axis_out("m_axis_out");

    for (size_t i = 0; i < num_words; ++i) {
        axis_evt3_word_t beat;
        beat.data = words16[i];
        beat.keep = 0x3;
        beat.strb = 0x3;
        beat.last = (i == num_words - 1) ? 1 : 0;
        s_axis_words.write(beat);
    }

    /* 3. Invoke the autonomous 2-block hardware pipeline ONCE with zero intervention */
    uint32_t evt3_flags = EVT3_FLAG_RESET_STATE | EVT3_FLAG_EMIT_END_PKT;
    uint32_t bin_width_us = 1000u;  /* 1 ms synchronous bins */
    uint64_t origin_time_us = 0u;   /* Auto-align to first decoded event */
    uint32_t min_bins = 0u;
    uint32_t a2s_flags = A2S_FLAGS_DEFAULT;

    uint32_t b00_words_consumed = 0;
    uint32_t b00_events_emitted = 0;
    uint32_t b00_ignored_words  = 0;
    uint32_t b00_wrap_count     = 0;
    uint32_t b00_status         = 0;

    uint32_t b01_events_emitted     = 0;
    uint32_t b01_bins_emitted       = 0;
    uint32_t b01_empty_bins_emitted = 0;
    uint32_t b01_total_tokens       = 0;
    uint32_t b01_status             = 0;

    std::cout << "[TB] Launching autonomous hardware pipeline (evt3_a2s_pipeline)...\n";
    evt3_a2s_pipeline(
        s_axis_words,
        m_axis_out,
        evt3_flags,
        bin_width_us,
        origin_time_us,
        min_bins,
        a2s_flags,
        b00_words_consumed,
        b00_events_emitted,
        b00_ignored_words,
        b00_wrap_count,
        b00_status,
        b01_events_emitted,
        b01_bins_emitted,
        b01_empty_bins_emitted,
        b01_total_tokens,
        b01_status
    );

    /* 4. Drain output AXI4-Stream (24-bit AOC v2 tokens + TUSER + TLAST) */
    std::vector<uint32_t> packed_tokens;
    packed_tokens.reserve(b01_total_tokens + 16);

    uint32_t last_seen_count = 0;
    bool last_was_final = false;

    while (!m_axis_out.empty()) {
        axis_aoc_out_t out_pkt = m_axis_out.read();
        uint32_t tdata = static_cast<uint32_t>(out_pkt.data) & 0x00FFFFFFu;
        uint32_t tuser = static_cast<uint32_t>(out_pkt.user) & 0x1u;
        uint32_t tlast = static_cast<uint32_t>(out_pkt.last) & 0x1u;

        /* Pack format matching golden_async_to_sync:
         *   [23:0] = TDATA (x[10:0], y[20:11], p[21], 0[23:22])
         *   [24]   = TUSER[0] (1 = Closing/Empty Tick, 0 = Event)
         *   [25]   = TLAST (1 = final token)
         */
        uint32_t packed = tdata | (tuser << 24) | (tlast << 25);
        packed_tokens.push_back(packed);

        if (tlast) {
            last_seen_count++;
            last_was_final = true;
        } else {
            last_was_final = false;
        }
    }

    /* 5. Save raw hardware output binary & telemetry to 03_outputs/ for independent analysis */
    std::ofstream fout_bin(OUTPUT_BIN_PATH, std::ios::binary | std::ios::trunc);
    if (!fout_bin) {
        std::cerr << "[ERROR] Cannot open output binary for writing: " << OUTPUT_BIN_PATH << "\n";
        return 1;
    }
    if (!packed_tokens.empty()) {
        fout_bin.write(
            reinterpret_cast<const char *>(packed_tokens.data()),
            static_cast<std::streamsize>(packed_tokens.size() * sizeof(uint32_t))
        );
    }
    fout_bin.close();

    std::ofstream fout_tel(OUTPUT_TEL_PATH, std::ios::trunc);
    if (!fout_tel) {
        std::cerr << "[ERROR] Cannot open telemetry file for writing: " << OUTPUT_TEL_PATH << "\n";
        return 1;
    }
    fout_tel << "input_words16=" << num_words << "\n";
    fout_tel << "evt3_flags=" << evt3_flags << "\n";
    fout_tel << "bin_width_us=" << bin_width_us << "\n";
    fout_tel << "origin_time_us=" << origin_time_us << "\n";
    fout_tel << "min_bins=" << min_bins << "\n";
    fout_tel << "a2s_flags=" << a2s_flags << "\n";
    fout_tel << "b00_words_consumed=" << b00_words_consumed << "\n";
    fout_tel << "b00_events_emitted=" << b00_events_emitted << "\n";
    fout_tel << "b00_ignored_words=" << b00_ignored_words << "\n";
    fout_tel << "b00_wrap_count=" << b00_wrap_count << "\n";
    fout_tel << "b00_status=" << b00_status << "\n";
    fout_tel << "b01_events_emitted=" << b01_events_emitted << "\n";
    fout_tel << "b01_bins_emitted=" << b01_bins_emitted << "\n";
    fout_tel << "b01_empty_bins_emitted=" << b01_empty_bins_emitted << "\n";
    fout_tel << "b01_total_tokens=" << b01_total_tokens << "\n";
    fout_tel << "b01_status=" << b01_status << "\n";
    fout_tel << "stream_tokens_captured=" << packed_tokens.size() << "\n";
    fout_tel << "tlast_count=" << last_seen_count << "\n";
    fout_tel << "tlast_on_final_token=" << (last_was_final ? 1 : 0) << "\n";
    fout_tel.close();

    /* 6. Print summary and perform structural self-checks */
    std::cout << "[TB] Pipeline Finished!\n";
    std::cout << "     Block 00 (EVT3) : words=" << b00_words_consumed
              << " events=" << b00_events_emitted
              << " ignored=" << b00_ignored_words
              << " wraps=" << b00_wrap_count
              << " status=" << b00_status << "\n";
    std::cout << "     Block 01b (A2S) : events=" << b01_events_emitted
              << " bins=" << b01_bins_emitted
              << " empty_bins=" << b01_empty_bins_emitted
              << " total_tokens=" << b01_total_tokens
              << " status=" << b01_status << "\n";
    std::cout << "     Captured Stream : " << packed_tokens.size() << " tokens saved to " << OUTPUT_BIN_PATH << "\n";

    bool ok = true;
    const uint32_t expected_b00_status = EVT3_STATUS_SHIFT_VALID | EVT3_STATUS_END_EMITTED;
    if (b00_status != expected_b00_status || b01_status != A2S_STATUS_OK) {
        std::cerr << "[FAIL] Unexpected status register! b00=" << b00_status
                  << " (exp " << expected_b00_status << "), b01=" << b01_status << "\n";
        ok = false;
    }
    if (b00_words_consumed != num_words) {
        std::cerr << "[FAIL] Word count mismatch: consumed=" << b00_words_consumed << " expected=" << num_words << "\n";
        ok = false;
    }
    if (b00_events_emitted != b01_events_emitted) {
        std::cerr << "[FAIL] Inter-block event loss! B00 emitted=" << b00_events_emitted
                  << " vs B01 received=" << b01_events_emitted << "\n";
        ok = false;
    }
    if (packed_tokens.size() != b01_total_tokens) {
        std::cerr << "[FAIL] Stream token count mismatch!\n";
        ok = false;
    }
    if (last_seen_count != 1 || !last_was_final) {
        std::cerr << "[FAIL] TLAST protocol error: count=" << last_seen_count << " on_final=" << last_was_final << "\n";
        ok = false;
    }

    if (ok) {
        std::cout << "[PASS] Autonomous 2-block hardware pipeline structural & protocol checks PASSED!\n";
        return 0;
    }
    return 1;
}

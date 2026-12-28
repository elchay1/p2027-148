#ifndef EVT3_A2S_PIPELINE_H
#define EVT3_A2S_PIPELINE_H

#include <stdint.h>
#include <hls_stream.h>
#include <ap_axi_sdata.h>

#include "evt3_decoder.h"
#include "async_to_sync_stream.h"

/*
 * Autonomous 2-Block Hardware Pipeline Top-Level:
 *   s_axis_words (16-bit raw EVT3)
 *       --> [Block 00: evt3_decoder]
 *       --> [Internal Hardware FIFO: 64-bit x 512]
 *       --> [Block 01b: async_to_sync_stream]
 *       --> m_axis_out (24-bit AOC v2 tokens + TUSER Closing/Empty-Ticks)
 *
 * Runs concurrently under #pragma HLS DATAFLOW with zero intervention
 * between Block 00 and Block 01b.
 */
void evt3_a2s_pipeline(
    hls::stream<axis_evt3_word_t> &s_axis_words,
    hls::stream<axis_aoc_out_t>   &m_axis_out,
    uint32_t evt3_flags,
    uint32_t bin_width_us,
    uint64_t origin_time_us,
    uint32_t min_bins,
    uint32_t a2s_flags,
    uint32_t &b00_words_consumed_o,
    uint32_t &b00_events_emitted_o,
    uint32_t &b00_ignored_words_o,
    uint32_t &b00_wrap_count_o,
    uint32_t &b00_status_o,
    uint32_t &b01_events_emitted_o,
    uint32_t &b01_bins_emitted_o,
    uint32_t &b01_empty_bins_emitted_o,
    uint32_t &b01_total_tokens_o,
    uint32_t &b01_status_o
);

#endif /* EVT3_A2S_PIPELINE_H */

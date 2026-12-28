#include "evt3_a2s_pipeline.h"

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
) {
#pragma HLS INTERFACE axis port=s_axis_words
#pragma HLS INTERFACE axis port=m_axis_out
#pragma HLS INTERFACE s_axilite port=evt3_flags               bundle=control
#pragma HLS INTERFACE s_axilite port=bin_width_us             bundle=control
#pragma HLS INTERFACE s_axilite port=origin_time_us           bundle=control
#pragma HLS INTERFACE s_axilite port=min_bins                 bundle=control
#pragma HLS INTERFACE s_axilite port=a2s_flags                bundle=control
#pragma HLS INTERFACE s_axilite port=b00_words_consumed_o     bundle=control
#pragma HLS INTERFACE s_axilite port=b00_events_emitted_o     bundle=control
#pragma HLS INTERFACE s_axilite port=b00_ignored_words_o      bundle=control
#pragma HLS INTERFACE s_axilite port=b00_wrap_count_o         bundle=control
#pragma HLS INTERFACE s_axilite port=b00_status_o             bundle=control
#pragma HLS INTERFACE s_axilite port=b01_events_emitted_o     bundle=control
#pragma HLS INTERFACE s_axilite port=b01_bins_emitted_o       bundle=control
#pragma HLS INTERFACE s_axilite port=b01_empty_bins_emitted_o bundle=control
#pragma HLS INTERFACE s_axilite port=b01_total_tokens_o       bundle=control
#pragma HLS INTERFACE s_axilite port=b01_status_o             bundle=control
#pragma HLS INTERFACE s_axilite port=return                   bundle=control

#pragma HLS DATAFLOW

    /* Internal 64-bit x 512 hardware FIFO matching axis_fifo_evt3_to_a2s in Vivado BD */
    hls::stream<axis_evt3_event_t> fifo_evt3_to_a2s("fifo_evt3_to_a2s");
#pragma HLS STREAM variable=fifo_evt3_to_a2s depth=512

    /* Stage 1: Block 00 - EVT3 Hardware Decoder (16-bit raw -> 64-bit events) */
    evt3_decoder(
        s_axis_words,
        fifo_evt3_to_a2s,
        evt3_flags,
        b00_words_consumed_o,
        b00_events_emitted_o,
        b00_ignored_words_o,
        b00_wrap_count_o,
        b00_status_o
    );

    /* Stage 2: Block 01b - Async-to-Sync Streamer (64-bit events -> 24-bit AOC v2 + 1ms Ticks) */
    async_to_sync_stream(
        fifo_evt3_to_a2s,
        m_axis_out,
        bin_width_us,
        origin_time_us,
        min_bins,
        a2s_flags,
        b01_events_emitted_o,
        b01_bins_emitted_o,
        b01_empty_bins_emitted_o,
        b01_total_tokens_o,
        b01_status_o
    );
}

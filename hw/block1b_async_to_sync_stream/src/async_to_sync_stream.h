#ifndef ASYNC_TO_SYNC_STREAM_H
#define ASYNC_TO_SYNC_STREAM_H

#include <stdint.h>
#include <ap_int.h>
#include <hls_stream.h>
#include <ap_axi_sdata.h>
#include "../../01_async_to_sync/01_spec/interface_contract.h"

/* Input 64-bit AXI4-Stream directly from Block 00 (evt3_decoder):
 *   TDATA[10:0]  = x (11-bit)
 *   TDATA[21:11] = y (11-bit)
 *   TDATA[22]    = p (1-bit)
 *   TDATA[62:23] = timestamp_us (40-bit)
 *   TUSER[0]     = 1 -> explicit end-of-stream marker from evt3_decoder (not an event!)
 *   TLAST        = 1 -> last beat of stream
 */
typedef ap_axiu<64, 1, 0, 0> axis_evt3_in_t;

/* Output 24-bit AXI4-Stream directly to Block 02 (aoc_v2_core):
 *   TDATA[23:0]  = {2'b0, p, y[9:0], x[10:0]} for event, 0 for closing/empty tick
 *   TUSER[0]     = 0 for event, 1 for closing/empty tick
 *   TLAST        = 1 on final emitted token
 */
typedef ap_axiu<24, 1, 0, 0> axis_aoc_out_t;

void async_to_sync_stream(
    hls::stream<axis_evt3_in_t>  &s_axis_events,
    hls::stream<axis_aoc_out_t>  &m_axis_out,
    uint32_t bin_width_us,
    uint64_t origin_time_us,
    uint32_t min_bins,
    uint32_t flags,
    uint32_t &events_emitted_o,
    uint32_t &bins_emitted_o,
    uint32_t &empty_bins_emitted_o,
    uint32_t &total_tokens_o,
    uint32_t &status_o
);

#endif /* ASYNC_TO_SYNC_STREAM_H */

#ifndef ASYNC_TO_SYNC_DDR_READER_H
#define ASYNC_TO_SYNC_DDR_READER_H

#include <ap_axi_sdata.h>
#include <ap_int.h>
#include <hls_stream.h>

// Output AXI4-Stream beat matching aoc-fpga-main/v2 contract:
//   TDATA[10:0]  = x (0..1279)
//   TDATA[20:11] = y (0..719)
//   TDATA[21]    = 0 (polarity ignored by detector)
//   TDATA[31:22] = 0
//   TUSER[0]     = 0 for event beat, 1 for 1 ms standalone closing tick
//   TLAST        = 1 on final closing tick of the transfer
typedef ap_axiu<32, 1, 0, 0> aoc_axis_t;

// Maximum single-call DDR depth declared for Co-Sim memory allocation
static const unsigned int MAX_DDR_EVENTS = 1024;

// Status flag bit definitions
static const unsigned int STATUS_NON_MONOTONIC = 0x1;
static const unsigned int STATUS_EMPTY_INPUT   = 0x2;
static const unsigned int STATUS_COORD_CLIPPED = 0x4;

void async_to_sync_ddr_reader(
    const ap_uint<64> *ddr_events,
    hls::stream<aoc_axis_t> &m_axis_out,
    ap_uint<32> event_count,
    ap_uint<32> bin_period_us,
    ap_uint<32> min_bins,
    ap_uint<32> &origin_us_out,
    ap_uint<32> &beats_emitted,
    ap_uint<32> &bins_closed,
    ap_uint<32> &empty_bins_emitted,
    ap_uint<32> &status_flags
);

#endif // ASYNC_TO_SYNC_DDR_READER_H

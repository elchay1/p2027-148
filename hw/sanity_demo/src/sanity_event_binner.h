#ifndef SANITY_EVENT_BINNER_H
#define SANITY_EVENT_BINNER_H

#include <ap_axi_sdata.h>
#include <ap_int.h>
#include <hls_stream.h>

typedef ap_axiu<32, 1, 0, 0> event_axis_t;

void sanity_event_binner(
    hls::stream<event_axis_t> &s_axis_in,
    hls::stream<event_axis_t> &m_axis_out,
    ap_uint<32> word_count,
    ap_uint<32> &events_seen,
    ap_uint<32> &ticks_seen
);

#endif // SANITY_EVENT_BINNER_H

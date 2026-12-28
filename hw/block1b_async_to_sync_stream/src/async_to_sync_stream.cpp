#include "async_to_sync_stream.h"

static inline void emit_tick_s(hls::stream<axis_aoc_out_t> &m_axis_out, bool is_last) {
#pragma HLS INLINE
    axis_aoc_out_t pkt;
    pkt.data = 0;
    pkt.keep = 0x7;
    pkt.strb = 0x7;
    pkt.user = 1;
    pkt.last = is_last ? 1 : 0;
    m_axis_out.write(pkt);
}

static inline void emit_event_s(
    hls::stream<axis_aoc_out_t> &m_axis_out,
    ap_uint<11> x,
    ap_uint<10> y,
    ap_uint<1> p,
    bool is_last
) {
#pragma HLS INLINE
    ap_uint<24> tdata = 0;
    tdata.range(10, 0)  = x;
    tdata.range(20, 11) = y;
    tdata[21]           = p;
    tdata.range(23, 22) = 0;

    axis_aoc_out_t pkt;
    pkt.data = tdata;
    pkt.keep = 0x7;
    pkt.strb = 0x7;
    pkt.user = 0;
    pkt.last = is_last ? 1 : 0;
    m_axis_out.write(pkt);
}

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
) {
#pragma HLS INTERFACE axis port=s_axis_events
#pragma HLS INTERFACE axis port=m_axis_out
#pragma HLS INTERFACE s_axilite port=bin_width_us bundle=control
#pragma HLS INTERFACE s_axilite port=origin_time_us bundle=control
#pragma HLS INTERFACE s_axilite port=min_bins bundle=control
#pragma HLS INTERFACE s_axilite port=flags bundle=control
#pragma HLS INTERFACE s_axilite port=events_emitted_o bundle=control
#pragma HLS INTERFACE s_axilite port=bins_emitted_o bundle=control
#pragma HLS INTERFACE s_axilite port=empty_bins_emitted_o bundle=control
#pragma HLS INTERFACE s_axilite port=total_tokens_o bundle=control
#pragma HLS INTERFACE s_axilite port=status_o bundle=control
#pragma HLS INTERFACE s_axilite port=return bundle=control

    uint32_t events_emitted     = 0u;
    uint32_t bins_emitted       = 0u;
    uint32_t empty_bins_emitted = 0u;
    uint32_t status             = A2S_STATUS_OK;

    if (bin_width_us == 0u) {
        /* Drain incoming stream cleanly until TLAST/TUSER end marker so upstream never deadlocks */
    DRAIN_INVALID_LOOP:
        while (true) {
#pragma HLS PIPELINE II=1
#pragma HLS LOOP_TRIPCOUNT min=1 max=64 avg=8
            axis_evt3_in_t p = s_axis_events.read();
            if (p.last || p.user[0]) {
                break;
            }
        }
        events_emitted_o     = 0u;
        bins_emitted_o       = 0u;
        empty_bins_emitted_o = 0u;
        total_tokens_o       = 0u;
        status_o             = A2S_STATUS_INVALID_CFG;
        return;
    }

    const bool auto_origin     = ((flags & A2S_FLAG_AUTO_ORIGIN) != 0u);
    const bool close_final_bin = ((flags & A2S_FLAG_CLOSE_FINAL_BIN) != 0u);
    const uint64_t bw64        = (uint64_t)bin_width_us;

    /* Read first stream beat */
    axis_evt3_in_t first_pkt = s_axis_events.read();
    if (first_pkt.user[0]) {
        /* Stream contained only the evt3_decoder end packet (0 real events) */
    EMPTY_STREAM_LOOP:
        for (uint32_t b = 0; b < min_bins; ++b) {
#pragma HLS PIPELINE II=1
#pragma HLS LOOP_TRIPCOUNT min=0 max=100 avg=10
            emit_tick_s(m_axis_out, (b + 1u == min_bins));
        }
        events_emitted_o     = 0u;
        bins_emitted_o       = min_bins;
        empty_bins_emitted_o = min_bins;
        total_tokens_o       = min_bins;
        status_o             = status;
        return;
    }

    ap_uint<11> cur_x   = first_pkt.data.range(10, 0);
    ap_uint<10> cur_y   = first_pkt.data.range(20, 11);
    ap_uint<1>  cur_p   = first_pkt.data[22];
    uint64_t    first_t = (uint64_t)first_pkt.data.range(62, 23);
    bool        in_last = (first_pkt.last != 0);

    const uint64_t t0   = auto_origin ? first_t : (origin_time_us & A2S_IN_T_MASK);
    uint64_t bin_end    = t0 + bw64;
    uint64_t prev_t     = t0;
    uint32_t bin_evt_cnt = 0u;

    uint64_t cur_t = first_t;
    if (cur_t < t0) {
        status |= A2S_STATUS_BEFORE_ORIGIN;
        cur_t = t0;
    }
    prev_t = cur_t;

    /* One-event lookahead so we know with 100% certainty if an event is the last real event
     * even when evt3_decoder sends an explicit trailing TUSER=1 end packet! */
    bool have_cur  = true;
    bool have_next = false;
    ap_uint<11> next_x = 0;
    ap_uint<10> next_y = 0;
    ap_uint<1>  next_p = 0;
    uint64_t    next_t = 0;

    if (!in_last) {
        axis_evt3_in_t peek_pkt = s_axis_events.read();
        if (!peek_pkt.user[0]) {
            have_next = true;
            next_x = peek_pkt.data.range(10, 0);
            next_y = peek_pkt.data.range(20, 11);
            next_p = peek_pkt.data[22];
            next_t = (uint64_t)peek_pkt.data.range(62, 23);
            in_last = (peek_pkt.last != 0);
        } else {
            in_last = true;
        }
    }

MAIN_STREAM_LOOP:
    while (have_cur) {
#pragma HLS PIPELINE II=1
#pragma HLS LOOP_TRIPCOUNT min=1 max=4200 avg=600
        if (cur_t >= bin_end) {
            emit_tick_s(m_axis_out, false);
            bins_emitted++;
            if (bin_evt_cnt == 0u) {
                empty_bins_emitted++;
            }
            bin_evt_cnt = 0u;
            bin_end += bw64;
        } else {
            bool is_last_event = !have_next;
            bool will_emit_trailing_ticks = close_final_bin || (bins_emitted < min_bins);
            bool is_last_tok = is_last_event && !will_emit_trailing_ticks;

            emit_event_s(m_axis_out, cur_x, cur_y, cur_p, is_last_tok);
            events_emitted++;
            bin_evt_cnt++;

            if (have_next) {
                cur_x = next_x;
                cur_y = next_y;
                cur_p = next_p;
                uint64_t t_clamped = next_t;
                if (t_clamped < t0) {
                    status |= A2S_STATUS_BEFORE_ORIGIN;
                    t_clamped = t0;
                }
                if (t_clamped < prev_t) {
                    status |= A2S_STATUS_OUT_OF_ORDER;
                    t_clamped = prev_t;
                }
                prev_t = t_clamped;
                cur_t  = t_clamped;

                have_next = false;
                if (!in_last) {
                    axis_evt3_in_t pkt = s_axis_events.read();
                    if (!pkt.user[0]) {
                        have_next = true;
                        next_x = pkt.data.range(10, 0);
                        next_y = pkt.data.range(20, 11);
                        next_p = pkt.data[22];
                        next_t = (uint64_t)pkt.data.range(62, 23);
                        in_last = (pkt.last != 0);
                    } else {
                        in_last = true;
                    }
                }
            } else {
                have_cur = false;
            }
        }
    }

    if (close_final_bin) {
        bool has_extra_after_close = ((bins_emitted + 1u) < min_bins);
        emit_tick_s(m_axis_out, !has_extra_after_close);
        bins_emitted++;
        if (bin_evt_cnt == 0u) {
            empty_bins_emitted++;
        }
        bin_evt_cnt = 0u;
    }

TRAILING_PAD_LOOP:
    while (bins_emitted < min_bins) {
#pragma HLS PIPELINE II=1
#pragma HLS LOOP_TRIPCOUNT min=0 max=100 avg=2
        bool is_final = ((bins_emitted + 1u) == min_bins);
        emit_tick_s(m_axis_out, is_final);
        bins_emitted++;
        empty_bins_emitted++;
    }

    events_emitted_o     = events_emitted;
    bins_emitted_o       = bins_emitted;
    empty_bins_emitted_o = empty_bins_emitted;
    total_tokens_o       = events_emitted + bins_emitted;
    status_o             = status;
}

#include "sanity_event_binner.h"

void sanity_event_binner(
    hls::stream<event_axis_t> &s_axis_in,
    hls::stream<event_axis_t> &m_axis_out,
    ap_uint<32> word_count,
    ap_uint<32> &events_seen,
    ap_uint<32> &ticks_seen
) {
#pragma HLS INTERFACE axis port=s_axis_in
#pragma HLS INTERFACE axis port=m_axis_out
#pragma HLS INTERFACE s_axilite port=word_count bundle=control
#pragma HLS INTERFACE s_axilite port=events_seen bundle=control
#pragma HLS INTERFACE s_axilite port=ticks_seen bundle=control
#pragma HLS INTERFACE s_axilite port=return bundle=control

    ap_uint<32> bin_id = 0;
    ap_uint<16> bin_events = 0;
    ap_uint<32> ev_cnt = 0;
    ap_uint<32> tk_cnt = 0;

process_loop:
    for (ap_uint<32> i = 0; i < word_count; ++i) {
#pragma HLS PIPELINE II=1
        event_axis_t in_beat = s_axis_in.read();
        event_axis_t out_beat;
        out_beat.keep = 0xF;
        out_beat.strb = 0xF;
        out_beat.last = in_beat.last;

        if (in_beat.user == 1) {
            // 1 ms closing tick: emit bin summary, ignore input TDATA
            ap_uint<32> packed = 0;
            packed.range(7, 0)   = bin_id.range(7, 0);
            packed.range(23, 8)  = bin_events;
            packed.range(31, 24) = 0xFF;

            out_beat.data = packed;
            out_beat.user = 1;
            m_axis_out.write(out_beat);

            tk_cnt++;
            bin_id++;
            bin_events = 0;
        } else {
            // Decoded event beat: map (x>>6, y>>6) onto clipped 20x11 grid
            ap_uint<11> x = in_beat.data.range(10, 0);
            ap_uint<10> y = in_beat.data.range(20, 11);

            ap_uint<5> gx_raw = x.range(10, 6);
            ap_uint<4> gy_raw = y.range(9, 6);

            ap_uint<5> gx = (gx_raw > 19) ? (ap_uint<5>)19 : gx_raw;
            ap_uint<4> gy = (gy_raw > 10) ? (ap_uint<4>)10 : gy_raw;

            // cell_id = gy * 20 + gx = (gy << 4) + (gy << 2) + gx (shift-add, 0 DSP)
            ap_uint<8> cell_id = ((ap_uint<8>)gy << 4) + ((ap_uint<8>)gy << 2) + (ap_uint<8>)gx;

            if (bin_events != 0xFFFF) {
                bin_events++;
            }
            ev_cnt++;

            ap_uint<32> packed = 0;
            packed.range(7, 0)   = cell_id;
            packed.range(23, 8)  = bin_events;
            packed.range(31, 24) = bin_id.range(7, 0);

            out_beat.data = packed;
            out_beat.user = 0;
            m_axis_out.write(out_beat);
        }
    }

    events_seen = ev_cnt;
    ticks_seen  = tk_cnt;
}

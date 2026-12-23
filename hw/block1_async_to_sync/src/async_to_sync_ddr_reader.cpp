#include "async_to_sync_ddr_reader.h"

static inline aoc_axis_t make_axis_beat(ap_uint<32> data, ap_uint<1> user, ap_uint<1> last) {
#pragma HLS INLINE
    aoc_axis_t b;
    b.data = data;
    b.keep = 0xF;
    b.strb = 0xF;
    b.user = user;
    b.last = last;
    return b;
}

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
) {
#pragma HLS INTERFACE m_axi     port=ddr_events         offset=slave bundle=gmem_in depth=1024 max_read_burst_length=64
#pragma HLS INTERFACE axis      port=m_axis_out
#pragma HLS INTERFACE s_axilite port=ddr_events         bundle=control
#pragma HLS INTERFACE s_axilite port=event_count        bundle=control
#pragma HLS INTERFACE s_axilite port=bin_period_us      bundle=control
#pragma HLS INTERFACE s_axilite port=min_bins           bundle=control
#pragma HLS INTERFACE s_axilite port=origin_us_out      bundle=control
#pragma HLS INTERFACE s_axilite port=beats_emitted      bundle=control
#pragma HLS INTERFACE s_axilite port=bins_closed        bundle=control
#pragma HLS INTERFACE s_axilite port=empty_bins_emitted bundle=control
#pragma HLS INTERFACE s_axilite port=status_flags       bundle=control
#pragma HLS INTERFACE s_axilite port=return             bundle=control

    const ap_uint<40> period = (bin_period_us == 0) ? (ap_uint<40>)1000 : (ap_uint<40>)bin_period_us;

    ap_uint<32> beats_cnt  = 0;
    ap_uint<32> bins_cnt   = 0;
    ap_uint<32> empty_cnt  = 0;
    ap_uint<32> flags      = 0;
    ap_uint<32> origin_out = 0;

    if (event_count == 0) {
        flags |= STATUS_EMPTY_INPUT;
    empty_only_loop:
        for (ap_uint<32> k = 0; k < min_bins; ++k) {
#pragma HLS PIPELINE II=1
            ap_uint<1> is_last = (k == (min_bins - 1)) ? (ap_uint<1>)1 : (ap_uint<1>)0;
            m_axis_out.write(make_axis_beat(0, 1, is_last));
            beats_cnt++;
            bins_cnt++;
            empty_cnt++;
        }
        origin_us_out      = 0;
        beats_emitted      = beats_cnt;
        bins_closed        = bins_cnt;
        empty_bins_emitted = empty_cnt;
        status_flags       = flags;
        return;
    }

    // Track bin boundaries with an integer edge accumulator (0 dividers, 0 DSP)
    ap_uint<40> next_bin_edge = 0;
    ap_uint<40> last_t        = 0;
    bool        bin_has_ev    = false;

read_events_loop:
    for (ap_uint<32> i = 0; i < event_count; ++i) {
        ap_uint<64> word = ddr_events[i];

        ap_uint<11> x_raw = word.range(10, 0);
        ap_uint<11> y_raw = word.range(21, 11);
        ap_uint<40> t_raw = word.range(62, 23);

        ap_uint<40> t_eff;
        if (i == 0) {
            origin_out    = t_raw.range(31, 0);
            next_bin_edge = t_raw + period;
            last_t        = t_raw;
            t_eff         = t_raw;
        } else {
            if (t_raw < last_t) {
                flags |= STATUS_NON_MONOTONIC;
                t_eff  = last_t;
            } else {
                t_eff  = t_raw;
                last_t = t_raw;
            }
        }

        ap_uint<11> x_clean = x_raw;
        if (x_raw > 1279) {
            x_clean = 1279;
            flags  |= STATUS_COORD_CLIPPED;
        }

        ap_uint<10> y_clean;
        if (y_raw > 719) {
            y_clean = 719;
            flags  |= STATUS_COORD_CLIPPED;
        } else {
            y_clean = y_raw.range(9, 0);
        }

        // Emit standalone 1 ms closing ticks (TUSER=1) for every crossed bin,
        // including empty idle bins so downstream LIF neurons decay cleanly.
    emit_ticks_loop:
        while (t_eff >= next_bin_edge) {
#pragma HLS PIPELINE II=1
            m_axis_out.write(make_axis_beat(0, 1, 0));
            beats_cnt++;
            bins_cnt++;
            if (!bin_has_ev) {
                empty_cnt++;
            }
            bin_has_ev    = false;
            next_bin_edge += period;
        }

        // Emit packed AOC v2 decoded event beat (TUSER=0, polarity zeroed)
        ap_uint<32> ev_data = 0;
        ev_data.range(10, 0)  = x_clean;
        ev_data.range(20, 11) = y_clean;
        m_axis_out.write(make_axis_beat(ev_data, 0, 0));
        beats_cnt++;
        bin_has_ev = true;
    }

    // Close final active bin plus any extra trailing empty bins up to min_bins
    ap_uint<32> total_trailing = 1;
    if (min_bins > (bins_cnt + 1)) {
        total_trailing = min_bins - bins_cnt;
    }

trailing_ticks_loop:
    for (ap_uint<32> k = 0; k < total_trailing; ++k) {
#pragma HLS PIPELINE II=1
        ap_uint<1> is_last = (k == (total_trailing - 1)) ? (ap_uint<1>)1 : (ap_uint<1>)0;
        m_axis_out.write(make_axis_beat(0, 1, is_last));
        beats_cnt++;
        bins_cnt++;
        if (k > 0) {
            empty_cnt++;
        }
    }

    origin_us_out      = origin_out;
    beats_emitted      = beats_cnt;
    bins_closed        = bins_cnt;
    empty_bins_emitted = empty_cnt;
    status_flags       = flags;
}

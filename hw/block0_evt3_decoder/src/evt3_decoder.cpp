#include "evt3_decoder.h"

enum Evt3State {
    READ_WORD,
    EMIT_SINGLE,
    EMIT_VECT12,
    EMIT_VECT8,
    SEND_END
};

static axis_evt3_event_t pack_event(
    ap_uint<11> x,
    ap_uint<11> y,
    ap_uint<1>  p,
    ap_uint<40> t,
    bool        last,
    bool        user
) {
#pragma HLS INLINE

    axis_evt3_event_t pkt;
    ap_uint<64> data = 0;

    data.range(10, 0)  = x;
    data.range(21, 11) = y;
    data[22]           = p;
    data.range(62, 23) = t;
    data[63]           = 0;

    pkt.data = data;
    pkt.keep = -1;
    pkt.strb = -1;
    pkt.user = user ? ap_uint<1>(1) : ap_uint<1>(0);
    pkt.last = last ? ap_uint<1>(1) : ap_uint<1>(0);

    return pkt;
}

void evt3_decoder(
    hls::stream<axis_evt3_word_t>  &s_axis_words,
    hls::stream<axis_evt3_event_t> &m_axis_events,
    uint32_t flags,
    uint32_t &words_consumed_o,
    uint32_t &events_emitted_o,
    uint32_t &ignored_words_o,
    uint32_t &wrap_count_o,
    uint32_t &status_o
) {
#pragma HLS INTERFACE axis port=s_axis_words
#pragma HLS INTERFACE axis port=m_axis_events
#pragma HLS INTERFACE s_axilite port=flags            bundle=control
#pragma HLS INTERFACE s_axilite port=words_consumed_o bundle=control
#pragma HLS INTERFACE s_axilite port=events_emitted_o bundle=control
#pragma HLS INTERFACE s_axilite port=ignored_words_o  bundle=control
#pragma HLS INTERFACE s_axilite port=wrap_count_o     bundle=control
#pragma HLS INTERFACE s_axilite port=status_o         bundle=control
#pragma HLS INTERFACE s_axilite port=return           bundle=control

    /* Persistent decoder context across DMA chunks (reset only on EVT3_FLAG_RESET_STATE) */
    static ap_uint<11> current_y = 0;
    static ap_uint<11> current_x_base = 0;
    static ap_uint<1>  current_pol = 0;

    static ap_uint<12> time_high = 0;
    static ap_uint<12> time_low = 0;

    static ap_uint<40> current_t_raw = 0;
    static ap_uint<40> time_high_wrap_offset = 0;

    static ap_uint<12> last_time_high = 0;
    static bool        last_time_high_valid = false;

    static ap_uint<40> timestamp_shift_base = 0;
    static bool        timestamp_shift_valid = false;

    const ap_uint<40> TIME_LOW_MOD  = EVT3_TIME_LOW_MOD;
    const ap_uint<40> TIME_FULL_MOD = EVT3_TIME_FULL_MOD;

    const bool reset_state  = ((flags & EVT3_FLAG_RESET_STATE) != 0u);
    const bool emit_end_pkt = ((flags & EVT3_FLAG_EMIT_END_PKT) != 0u);

    if (reset_state) {
        current_y             = 0;
        current_x_base        = 0;
        current_pol           = 0;
        time_high             = 0;
        time_low              = 0;
        current_t_raw         = 0;
        time_high_wrap_offset = 0;
        last_time_high        = 0;
        last_time_high_valid  = false;
        timestamp_shift_base  = 0;
        timestamp_shift_valid = false;
    }

    Evt3State state = READ_WORD;

    ap_uint<11> pending_x = 0;
    ap_uint<11> pending_y = 0;
    ap_uint<1>  pending_p = 0;
    ap_uint<40> pending_t = 0;

    ap_uint<12> vector_valid_12 = 0;
    ap_uint<8>  vector_valid_8 = 0;
    ap_uint<4>  vector_idx = 0;

    bool input_last_seen = false;
    bool finished = false;

    uint32_t words_consumed = 0;
    uint32_t events_emitted = 0;
    uint32_t ignored_words  = 0;
    uint32_t wrap_count     = 0;
    bool     end_emitted    = false;

main_fsm:
    while (!finished) {
#pragma HLS PIPELINE II=1
#pragma HLS LOOP_TRIPCOUNT min=1 max=4096 avg=512

        switch (state) {

        case READ_WORD:
        {
            axis_evt3_word_t in_pkt = s_axis_words.read();
            words_consumed++;

            ap_uint<16> w       = in_pkt.data;
            ap_uint<4>  typ     = w.range(15, 12);
            ap_uint<12> payload = w.range(11, 0);

            if (in_pkt.last) {
                input_last_seen = true;
            }

            if (typ == EVT3_TYPE_ADDR_Y) {
                /* EVT_ADDR_Y */
                current_y = payload.range(10, 0);

                if (input_last_seen) {
                    if (emit_end_pkt) {
                        state = SEND_END;
                    } else {
                        finished = true;
                    }
                }
            }
            else if (typ == EVT3_TYPE_ADDR_X) {
                /* EVT_ADDR_X */
                current_pol = payload[11];

                pending_x = payload.range(10, 0);
                pending_y = current_y;
                pending_p = current_pol;

                if (timestamp_shift_valid) {
                    pending_t = current_t_raw - timestamp_shift_base;
                } else {
                    pending_t = current_t_raw;
                }

                state = EMIT_SINGLE;
            }
            else if (typ == EVT3_TYPE_VECT_BASE_X) {
                /* VECT_BASE_X */
                current_pol    = payload[11];
                current_x_base = payload.range(10, 0);

                if (input_last_seen) {
                    if (emit_end_pkt) {
                        state = SEND_END;
                    } else {
                        finished = true;
                    }
                }
            }
            else if (typ == EVT3_TYPE_VECT_12) {
                /* VECT_12 */
                vector_valid_12 = payload;
                vector_idx      = 0;

                if (timestamp_shift_valid) {
                    pending_t = current_t_raw - timestamp_shift_base;
                } else {
                    pending_t = current_t_raw;
                }

                state = EMIT_VECT12;
            }
            else if (typ == EVT3_TYPE_VECT_8) {
                /* VECT_8 */
                vector_valid_8 = payload.range(7, 0);
                vector_idx     = 0;

                if (timestamp_shift_valid) {
                    pending_t = current_t_raw - timestamp_shift_base;
                } else {
                    pending_t = current_t_raw;
                }

                state = EMIT_VECT8;
            }
            else if (typ == EVT3_TYPE_TIME_LOW) {
                /* EVT_TIME_LOW */
                time_low = payload;

                current_t_raw =
                    time_high_wrap_offset +
                    (((ap_uint<40>)time_high) << 12) +
                    (ap_uint<40>)time_low;

                if (input_last_seen) {
                    if (emit_end_pkt) {
                        state = SEND_END;
                    } else {
                        finished = true;
                    }
                }
            }
            else if (typ == EVT3_TYPE_TIME_HIGH) {
                /* EVT_TIME_HIGH */
                ap_uint<12> new_time_high = payload;

                if (last_time_high_valid) {
                    if (new_time_high < last_time_high) {
                        time_high_wrap_offset += TIME_FULL_MOD;
                        wrap_count++;
                    }
                }

                time_high            = new_time_high;
                last_time_high       = new_time_high;
                last_time_high_valid = true;

                current_t_raw =
                    time_high_wrap_offset +
                    (((ap_uint<40>)time_high) << 12) +
                    (ap_uint<40>)time_low;

                if (!timestamp_shift_valid) {
                    timestamp_shift_base  = current_t_raw - TIME_LOW_MOD;
                    timestamp_shift_valid = true;
                }

                if (input_last_seen) {
                    if (emit_end_pkt) {
                        state = SEND_END;
                    } else {
                        finished = true;
                    }
                }
            }
            else {
                /* Ignored EVT3 word */
                ignored_words++;

                if (input_last_seen) {
                    if (emit_end_pkt) {
                        state = SEND_END;
                    } else {
                        finished = true;
                    }
                }
            }

            break;
        }

        case EMIT_SINGLE:
        {
            axis_evt3_event_t out_pkt = pack_event(
                pending_x,
                pending_y,
                pending_p,
                pending_t,
                false,
                false
            );

            m_axis_events.write(out_pkt);
            events_emitted++;

            if (input_last_seen) {
                if (emit_end_pkt) {
                    state = SEND_END;
                } else {
                    finished = true;
                }
            } else {
                state = READ_WORD;
            }

            break;
        }

        case EMIT_VECT12:
        {
            if (vector_valid_12[vector_idx]) {
                ap_uint<11> x = current_x_base + (ap_uint<11>)vector_idx;

                axis_evt3_event_t out_pkt = pack_event(
                    x,
                    current_y,
                    current_pol,
                    pending_t,
                    false,
                    false
                );

                m_axis_events.write(out_pkt);
                events_emitted++;
            }

            vector_idx++;

            if (vector_idx == 12) {
                current_x_base = current_x_base + (ap_uint<11>)12;

                if (input_last_seen) {
                    if (emit_end_pkt) {
                        state = SEND_END;
                    } else {
                        finished = true;
                    }
                } else {
                    state = READ_WORD;
                }
            }

            break;
        }

        case EMIT_VECT8:
        {
            if (vector_valid_8[vector_idx]) {
                ap_uint<11> x = current_x_base + (ap_uint<11>)vector_idx;

                axis_evt3_event_t out_pkt = pack_event(
                    x,
                    current_y,
                    current_pol,
                    pending_t,
                    false,
                    false
                );

                m_axis_events.write(out_pkt);
                events_emitted++;
            }

            vector_idx++;

            if (vector_idx == 8) {
                current_x_base = current_x_base + (ap_uint<11>)8;

                if (input_last_seen) {
                    if (emit_end_pkt) {
                        state = SEND_END;
                    } else {
                        finished = true;
                    }
                } else {
                    state = READ_WORD;
                }
            }

            break;
        }

        case SEND_END:
        {
            axis_evt3_event_t end_pkt = pack_event(
                0,
                0,
                0,
                0,
                true,
                true
            );

            m_axis_events.write(end_pkt);
            end_emitted = true;
            finished = true;

            break;
        }

        default:
        {
            finished = true;
            break;
        }

        }
    }

    uint32_t status = 0u;
    if (timestamp_shift_valid) {
        status |= EVT3_STATUS_SHIFT_VALID;
    }
    if (wrap_count > 0u) {
        status |= EVT3_STATUS_WRAP_SEEN;
    }
    if (end_emitted) {
        status |= EVT3_STATUS_END_EMITTED;
    }

    words_consumed_o = words_consumed;
    events_emitted_o = events_emitted;
    ignored_words_o  = ignored_words;
    wrap_count_o     = wrap_count;
    status_o         = status;
}

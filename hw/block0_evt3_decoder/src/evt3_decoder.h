#ifndef BLOCK00_EVT3_DECODER_H
#define BLOCK00_EVT3_DECODER_H

#include <ap_int.h>
#include <ap_axi_sdata.h>
#include <hls_stream.h>
#include <stdint.h>

#include "interface_contract.h"

typedef ap_axiu<16, 0, 0, 0> axis_evt3_word_t;
typedef ap_axiu<64, 1, 0, 0> axis_evt3_event_t;

void evt3_decoder(
    hls::stream<axis_evt3_word_t>  &s_axis_words,
    hls::stream<axis_evt3_event_t> &m_axis_events,
    uint32_t flags,
    uint32_t &words_consumed_o,
    uint32_t &events_emitted_o,
    uint32_t &ignored_words_o,
    uint32_t &wrap_count_o,
    uint32_t &status_o
);

#endif /* BLOCK00_EVT3_DECODER_H */

// ==============================================================
// Vitis HLS - High-Level Synthesis from C, C++ and OpenCL v2022.2 (64-bit)
// Tool Version Limit: 2019.12
// Copyright 1986-2022 Xilinx, Inc. All Rights Reserved.
// ==============================================================
// control
// 0x00 : Control signals
//        bit 0  - ap_start (Read/Write/COH)
//        bit 1  - ap_done (Read/COR)
//        bit 2  - ap_idle (Read)
//        bit 3  - ap_ready (Read/COR)
//        bit 7  - auto_restart (Read/Write)
//        bit 9  - interrupt (Read)
//        others - reserved
// 0x04 : Global Interrupt Enable Register
//        bit 0  - Global Interrupt Enable (Read/Write)
//        others - reserved
// 0x08 : IP Interrupt Enable Register (Read/Write)
//        bit 0 - enable ap_done interrupt (Read/Write)
//        bit 1 - enable ap_ready interrupt (Read/Write)
//        others - reserved
// 0x0c : IP Interrupt Status Register (Read/TOW)
//        bit 0 - ap_done (Read/TOW)
//        bit 1 - ap_ready (Read/TOW)
//        others - reserved
// 0x10 : Data signal of flags
//        bit 31~0 - flags[31:0] (Read/Write)
// 0x14 : reserved
// 0x18 : Data signal of words_consumed_o
//        bit 31~0 - words_consumed_o[31:0] (Read)
// 0x1c : Control signal of words_consumed_o
//        bit 0  - words_consumed_o_ap_vld (Read/COR)
//        others - reserved
// 0x28 : Data signal of events_emitted_o
//        bit 31~0 - events_emitted_o[31:0] (Read)
// 0x2c : Control signal of events_emitted_o
//        bit 0  - events_emitted_o_ap_vld (Read/COR)
//        others - reserved
// 0x38 : Data signal of ignored_words_o
//        bit 31~0 - ignored_words_o[31:0] (Read)
// 0x3c : Control signal of ignored_words_o
//        bit 0  - ignored_words_o_ap_vld (Read/COR)
//        others - reserved
// 0x48 : Data signal of wrap_count_o
//        bit 31~0 - wrap_count_o[31:0] (Read)
// 0x4c : Control signal of wrap_count_o
//        bit 0  - wrap_count_o_ap_vld (Read/COR)
//        others - reserved
// 0x58 : Data signal of status_o
//        bit 31~0 - status_o[31:0] (Read)
// 0x5c : Control signal of status_o
//        bit 0  - status_o_ap_vld (Read/COR)
//        others - reserved
// (SC = Self Clear, COR = Clear on Read, TOW = Toggle on Write, COH = Clear on Handshake)

#define XEVT3_DECODER_CONTROL_ADDR_AP_CTRL               0x00
#define XEVT3_DECODER_CONTROL_ADDR_GIE                   0x04
#define XEVT3_DECODER_CONTROL_ADDR_IER                   0x08
#define XEVT3_DECODER_CONTROL_ADDR_ISR                   0x0c
#define XEVT3_DECODER_CONTROL_ADDR_FLAGS_DATA            0x10
#define XEVT3_DECODER_CONTROL_BITS_FLAGS_DATA            32
#define XEVT3_DECODER_CONTROL_ADDR_WORDS_CONSUMED_O_DATA 0x18
#define XEVT3_DECODER_CONTROL_BITS_WORDS_CONSUMED_O_DATA 32
#define XEVT3_DECODER_CONTROL_ADDR_WORDS_CONSUMED_O_CTRL 0x1c
#define XEVT3_DECODER_CONTROL_ADDR_EVENTS_EMITTED_O_DATA 0x28
#define XEVT3_DECODER_CONTROL_BITS_EVENTS_EMITTED_O_DATA 32
#define XEVT3_DECODER_CONTROL_ADDR_EVENTS_EMITTED_O_CTRL 0x2c
#define XEVT3_DECODER_CONTROL_ADDR_IGNORED_WORDS_O_DATA  0x38
#define XEVT3_DECODER_CONTROL_BITS_IGNORED_WORDS_O_DATA  32
#define XEVT3_DECODER_CONTROL_ADDR_IGNORED_WORDS_O_CTRL  0x3c
#define XEVT3_DECODER_CONTROL_ADDR_WRAP_COUNT_O_DATA     0x48
#define XEVT3_DECODER_CONTROL_BITS_WRAP_COUNT_O_DATA     32
#define XEVT3_DECODER_CONTROL_ADDR_WRAP_COUNT_O_CTRL     0x4c
#define XEVT3_DECODER_CONTROL_ADDR_STATUS_O_DATA         0x58
#define XEVT3_DECODER_CONTROL_BITS_STATUS_O_DATA         32
#define XEVT3_DECODER_CONTROL_ADDR_STATUS_O_CTRL         0x5c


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
// 0x10 : Data signal of bin_width_us
//        bit 31~0 - bin_width_us[31:0] (Read/Write)
// 0x14 : reserved
// 0x18 : Data signal of origin_time_us
//        bit 31~0 - origin_time_us[31:0] (Read/Write)
// 0x1c : Data signal of origin_time_us
//        bit 31~0 - origin_time_us[63:32] (Read/Write)
// 0x20 : reserved
// 0x24 : Data signal of min_bins
//        bit 31~0 - min_bins[31:0] (Read/Write)
// 0x28 : reserved
// 0x2c : Data signal of flags
//        bit 31~0 - flags[31:0] (Read/Write)
// 0x30 : reserved
// 0x34 : Data signal of events_emitted_o
//        bit 31~0 - events_emitted_o[31:0] (Read)
// 0x38 : Control signal of events_emitted_o
//        bit 0  - events_emitted_o_ap_vld (Read/COR)
//        others - reserved
// 0x44 : Data signal of bins_emitted_o
//        bit 31~0 - bins_emitted_o[31:0] (Read)
// 0x48 : Control signal of bins_emitted_o
//        bit 0  - bins_emitted_o_ap_vld (Read/COR)
//        others - reserved
// 0x54 : Data signal of empty_bins_emitted_o
//        bit 31~0 - empty_bins_emitted_o[31:0] (Read)
// 0x58 : Control signal of empty_bins_emitted_o
//        bit 0  - empty_bins_emitted_o_ap_vld (Read/COR)
//        others - reserved
// 0x64 : Data signal of total_tokens_o
//        bit 31~0 - total_tokens_o[31:0] (Read)
// 0x68 : Control signal of total_tokens_o
//        bit 0  - total_tokens_o_ap_vld (Read/COR)
//        others - reserved
// 0x74 : Data signal of status_o
//        bit 31~0 - status_o[31:0] (Read)
// 0x78 : Control signal of status_o
//        bit 0  - status_o_ap_vld (Read/COR)
//        others - reserved
// (SC = Self Clear, COR = Clear on Read, TOW = Toggle on Write, COH = Clear on Handshake)

#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_AP_CTRL                   0x00
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_GIE                       0x04
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_IER                       0x08
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_ISR                       0x0c
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_BIN_WIDTH_US_DATA         0x10
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_BIN_WIDTH_US_DATA         32
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_ORIGIN_TIME_US_DATA       0x18
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_ORIGIN_TIME_US_DATA       64
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_MIN_BINS_DATA             0x24
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_MIN_BINS_DATA             32
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_FLAGS_DATA                0x2c
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_FLAGS_DATA                32
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_EVENTS_EMITTED_O_DATA     0x34
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_EVENTS_EMITTED_O_DATA     32
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_EVENTS_EMITTED_O_CTRL     0x38
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_BINS_EMITTED_O_DATA       0x44
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_BINS_EMITTED_O_DATA       32
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_BINS_EMITTED_O_CTRL       0x48
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_EMPTY_BINS_EMITTED_O_DATA 0x54
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_EMPTY_BINS_EMITTED_O_DATA 32
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_EMPTY_BINS_EMITTED_O_CTRL 0x58
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_TOTAL_TOKENS_O_DATA       0x64
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_TOTAL_TOKENS_O_DATA       32
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_TOTAL_TOKENS_O_CTRL       0x68
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_STATUS_O_DATA             0x74
#define XASYNC_TO_SYNC_STREAM_CONTROL_BITS_STATUS_O_DATA             32
#define XASYNC_TO_SYNC_STREAM_CONTROL_ADDR_STATUS_O_CTRL             0x78


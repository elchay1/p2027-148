`timescale 1ns / 1ps
// =============================================================================
// Project p-2027-148 — AXI4-Stream 24-bit+TUSER to 32-bit Loopback Packer
// Packs Block 01b (async_to_sync_stream) output into 32-bit DDR words for
// AXI DMA S2MM loopback verification on Avnet Ultra96-V2.
//
// Output 32-bit DDR Word Layout (bit-exact match to Golden Model & RTL Sim):
//   [23:0]  = s_axis_tdata[23:0]  (Event payload: x[10:0] | y[21:11] | p[22] | valid[23])
//   [24]    = s_axis_tuser[0]     (1 = Closing Tick / 1 ms bin boundary, 0 = Event)
//   [25]    = s_axis_tlast        (1 = Final token of stream)
//   [31:26] = 6'b000000           (Reserved / zero-padded)
//
// Zero-latency combinational pass-through: preserves full AXI4-Stream
// TVALID/TREADY backpressure and TLAST packet termination for AXI DMA S2MM.
// =============================================================================
module axis_24u_to_32_packer (
    (* X_INTERFACE_INFO = "xilinx.com:signal:clock:1.0 aclk CLK" *)
    (* X_INTERFACE_PARAMETER = "ASSOCIATED_BUSIF s_axis:m_axis, ASSOCIATED_RESET aresetn" *)
    input  wire        aclk,
    (* X_INTERFACE_INFO = "xilinx.com:signal:reset:1.0 aresetn RST" *)
    (* X_INTERFACE_PARAMETER = "POLARITY ACTIVE_LOW" *)
    input  wire        aresetn,

    // Slave AXI4-Stream (from axis_fifo_a2s_to_aoc: 24-bit TDATA + 1-bit TUSER)
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TDATA" *)
    input  wire [23:0] s_axis_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TKEEP" *)
    input  wire [2:0]  s_axis_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TSTRB" *)
    input  wire [2:0]  s_axis_tstrb,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TUSER" *)
    input  wire [0:0]  s_axis_tuser,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TLAST" *)
    input  wire        s_axis_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TVALID" *)
    input  wire        s_axis_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 s_axis TREADY" *)
    output wire        s_axis_tready,

    // Master AXI4-Stream (to axi_dma_0/S_AXIS_S2MM: 32-bit TDATA)
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_axis TDATA" *)
    output wire [31:0] m_axis_tdata,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_axis TKEEP" *)
    output wire [3:0]  m_axis_tkeep,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_axis TLAST" *)
    output wire        m_axis_tlast,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_axis TVALID" *)
    output wire        m_axis_tvalid,
    (* X_INTERFACE_INFO = "xilinx.com:interface:axis:1.0 m_axis TREADY" *)
    input  wire        m_axis_tready
);

    assign m_axis_tdata  = {6'b000000, s_axis_tlast, s_axis_tuser[0], s_axis_tdata};
    assign m_axis_tkeep  = 4'b1111;
    assign m_axis_tlast  = s_axis_tlast;
    assign m_axis_tvalid = s_axis_tvalid;
    assign s_axis_tready = m_axis_tready;

endmodule

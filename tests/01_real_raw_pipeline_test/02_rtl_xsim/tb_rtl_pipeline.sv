`timescale 1ns / 1ps

// ============================================================================
// Autonomous 2-Block Verilog RTL Pipeline Testbench (Vivado 2022.2 XSim)
//
// Connects the ACTUAL synthesized & exported Verilog IPs directly:
//   [TB DMA MM2S] --(AXI4-Stream 16b)--> [evt3_decoder (Block 00)]
//                 --(AXI4-Stream 64b)--> [async_to_sync_stream (Block 01b)]
//                 --(AXI4-Stream 24b)--> [TB Capture -> hw_rtl_tokens.bin]
//
// Both blocks are configured via their real s_axi_control AXI4-Lite ports
// (matching MicroBlaze bare-metal startup) and run concurrently as a true
// autonomous hardware pipeline with zero intervention between blocks.
// ============================================================================

module tb_rtl_pipeline;

    localparam string INPUT_BIN_PATH =
        "C:/Users/codac/Desktop/Antigravity_FPGA_Project/tests/01_real_raw_pipeline_test/01_input_prep/real_raw_input_words16.bin";
    localparam string OUTPUT_BIN_PATH =
        "C:/Users/codac/Desktop/Antigravity_FPGA_Project/tests/01_real_raw_pipeline_test/03_outputs/hw_rtl_tokens.bin";
    localparam string OUTPUT_TEL_PATH =
        "C:/Users/codac/Desktop/Antigravity_FPGA_Project/tests/01_real_raw_pipeline_test/03_outputs/hw_rtl_telemetry.txt";

    localparam int NUM_WORDS = 60000;

    // 100 MHz PL clock (10 ns period)
    reg ap_clk = 1'b0;
    always #5 ap_clk = ~ap_clk;

    reg ap_rst_n = 1'b0;

    // --- Block 00 Input AXI4-Stream (16-bit raw EVT3 words) ---
    reg  [15:0] s_words_tdata  = 16'd0;
    reg         s_words_tvalid = 1'b0;
    wire        s_words_tready;
    reg  [1:0]  s_words_tkeep  = 2'b11;
    reg  [1:0]  s_words_tstrb  = 2'b11;
    reg  [0:0]  s_words_tlast  = 1'b0;

    // --- Inter-Block AXI4-Stream (64-bit decoded events: Block 00 -> Block 01b) ---
    wire [63:0] mid_tdata;
    wire        mid_tvalid;
    wire        mid_tready;
    wire [7:0]  mid_tkeep;
    wire [7:0]  mid_tstrb;
    wire [0:0]  mid_tuser;
    wire [0:0]  mid_tlast;

    // --- Block 01b Output AXI4-Stream (24-bit AOC v2 tokens) ---
    wire [23:0] m_out_tdata;
    wire        m_out_tvalid;
    reg         m_out_tready = 1'b1;
    wire [2:0]  m_out_tkeep;
    wire [2:0]  m_out_tstrb;
    wire [0:0]  m_out_tuser;
    wire [0:0]  m_out_tlast;

    // --- Block 00 AXI4-Lite Control Bus ---
    reg         b00_awvalid = 0, b00_wvalid = 0, b00_bready = 0, b00_arvalid = 0, b00_rready = 0;
    wire        b00_awready, b00_wready, b00_bvalid, b00_arready, b00_rvalid;
    reg  [6:0]  b00_awaddr = 0, b00_araddr = 0;
    reg  [31:0] b00_wdata = 0;
    reg  [3:0]  b00_wstrb = 4'hF;
    wire [31:0] b00_rdata;
    wire [1:0]  b00_rresp, b00_bresp;
    wire        b00_irq;

    // --- Block 01b AXI4-Lite Control Bus ---
    reg         b01_awvalid = 0, b01_wvalid = 0, b01_bready = 0, b01_arvalid = 0, b01_rready = 0;
    wire        b01_awready, b01_wready, b01_bvalid, b01_arready, b01_rvalid;
    reg  [6:0]  b01_awaddr = 0, b01_araddr = 0;
    reg  [31:0] b01_wdata = 0;
    reg  [3:0]  b01_wstrb = 4'hF;
    wire [31:0] b01_rdata;
    wire [1:0]  b01_rresp, b01_bresp;
    wire        b01_irq;

    // --- Instantiate Actual Exported Verilog IP: Block 00 (evt3_decoder) ---
    evt3_decoder u_block00_evt3_decoder (
        .ap_clk                 (ap_clk),
        .ap_rst_n               (ap_rst_n),
        .s_axis_words_TDATA     (s_words_tdata),
        .s_axis_words_TVALID    (s_words_tvalid),
        .s_axis_words_TREADY    (s_words_tready),
        .s_axis_words_TKEEP     (s_words_tkeep),
        .s_axis_words_TSTRB     (s_words_tstrb),
        .s_axis_words_TLAST     (s_words_tlast),
        .m_axis_events_TDATA    (mid_tdata),
        .m_axis_events_TVALID   (mid_tvalid),
        .m_axis_events_TREADY   (mid_tready),
        .m_axis_events_TKEEP    (mid_tkeep),
        .m_axis_events_TSTRB    (mid_tstrb),
        .m_axis_events_TUSER    (mid_tuser),
        .m_axis_events_TLAST    (mid_tlast),
        .s_axi_control_AWVALID  (b00_awvalid),
        .s_axi_control_AWREADY  (b00_awready),
        .s_axi_control_AWADDR   (b00_awaddr),
        .s_axi_control_WVALID   (b00_wvalid),
        .s_axi_control_WREADY   (b00_wready),
        .s_axi_control_WDATA    (b00_wdata),
        .s_axi_control_WSTRB    (b00_wstrb),
        .s_axi_control_ARVALID  (b00_arvalid),
        .s_axi_control_ARREADY  (b00_arready),
        .s_axi_control_ARADDR   (b00_araddr),
        .s_axi_control_RVALID   (b00_rvalid),
        .s_axi_control_RREADY   (b00_rready),
        .s_axi_control_RDATA    (b00_rdata),
        .s_axi_control_RRESP    (b00_rresp),
        .s_axi_control_BVALID   (b00_bvalid),
        .s_axi_control_BREADY   (b00_bready),
        .s_axi_control_BRESP    (b00_bresp),
        .interrupt              (b00_irq)
    );

    // --- Instantiate Actual Exported Verilog IP: Block 01b (async_to_sync_stream) ---
    async_to_sync_stream u_block01b_a2s_stream (
        .ap_clk                 (ap_clk),
        .ap_rst_n               (ap_rst_n),
        .s_axis_events_TDATA    (mid_tdata),
        .s_axis_events_TVALID   (mid_tvalid),
        .s_axis_events_TREADY   (mid_tready),
        .s_axis_events_TKEEP    (mid_tkeep),
        .s_axis_events_TSTRB    (mid_tstrb),
        .s_axis_events_TUSER    (mid_tuser),
        .s_axis_events_TLAST    (mid_tlast),
        .m_axis_out_TDATA       (m_out_tdata),
        .m_axis_out_TVALID      (m_out_tvalid),
        .m_axis_out_TREADY      (m_out_tready),
        .m_axis_out_TKEEP       (m_out_tkeep),
        .m_axis_out_TSTRB       (m_out_tstrb),
        .m_axis_out_TUSER       (m_out_tuser),
        .m_axis_out_TLAST       (m_out_tlast),
        .s_axi_control_AWVALID  (b01_awvalid),
        .s_axi_control_AWREADY  (b01_awready),
        .s_axi_control_AWADDR   (b01_awaddr),
        .s_axi_control_WVALID   (b01_wvalid),
        .s_axi_control_WREADY   (b01_wready),
        .s_axi_control_WDATA    (b01_wdata),
        .s_axi_control_WSTRB    (b01_wstrb),
        .s_axi_control_ARVALID  (b01_arvalid),
        .s_axi_control_ARREADY  (b01_arready),
        .s_axi_control_ARADDR   (b01_araddr),
        .s_axi_control_RVALID   (b01_rvalid),
        .s_axi_control_RREADY   (b01_rready),
        .s_axi_control_RDATA    (b01_rdata),
        .s_axi_control_RRESP    (b01_rresp),
        .s_axi_control_BVALID   (b01_bvalid),
        .s_axi_control_BREADY   (b01_bready),
        .s_axi_control_BRESP    (b01_bresp),
        .interrupt              (b01_irq)
    );

    // --- AXI4-Lite Helper Tasks (Block 00) ---
    task automatic b00_write(input [6:0] addr, input [31:0] data);
        begin
            @(posedge ap_clk);
            b00_awaddr  <= addr;
            b00_awvalid <= 1'b1;
            b00_wdata   <= data;
            b00_wstrb   <= 4'hF;
            b00_wvalid  <= 1'b1;
            b00_bready  <= 1'b1;
            fork
                begin
                    do @(posedge ap_clk); while (!b00_awready);
                    b00_awvalid <= 1'b0;
                end
                begin
                    do @(posedge ap_clk); while (!b00_wready);
                    b00_wvalid <= 1'b0;
                end
            join
            do @(posedge ap_clk); while (!b00_bvalid);
            b00_bready <= 1'b0;
            @(posedge ap_clk);
        end
    endtask

    task automatic b00_read(input [6:0] addr, output [31:0] data);
        begin
            @(posedge ap_clk);
            b00_araddr  <= addr;
            b00_arvalid <= 1'b1;
            b00_rready  <= 1'b1;
            do @(posedge ap_clk); while (!b00_arready);
            b00_arvalid <= 1'b0;
            do @(posedge ap_clk); while (!b00_rvalid);
            data = b00_rdata;
            b00_rready <= 1'b0;
            @(posedge ap_clk);
        end
    endtask

    // --- AXI4-Lite Helper Tasks (Block 01b) ---
    task automatic b01_write(input [6:0] addr, input [31:0] data);
        begin
            @(posedge ap_clk);
            b01_awaddr  <= addr;
            b01_awvalid <= 1'b1;
            b01_wdata   <= data;
            b01_wstrb   <= 4'hF;
            b01_wvalid  <= 1'b1;
            b01_bready  <= 1'b1;
            fork
                begin
                    do @(posedge ap_clk); while (!b01_awready);
                    b01_awvalid <= 1'b0;
                end
                begin
                    do @(posedge ap_clk); while (!b01_wready);
                    b01_wvalid <= 1'b0;
                end
            join
            do @(posedge ap_clk); while (!b01_bvalid);
            b01_bready <= 1'b0;
            @(posedge ap_clk);
        end
    endtask

    task automatic b01_read(input [6:0] addr, output [31:0] data);
        begin
            @(posedge ap_clk);
            b01_araddr  <= addr;
            b01_arvalid <= 1'b1;
            b01_rready  <= 1'b1;
            do @(posedge ap_clk); while (!b01_arready);
            b01_arvalid <= 1'b0;
            do @(posedge ap_clk); while (!b01_rvalid);
            data = b01_rdata;
            b01_rready <= 1'b0;
            @(posedge ap_clk);
        end
    endtask

    // --- Storage & Cycle Counter ---
    reg [15:0] input_words [0:NUM_WORDS-1];
    reg [31:0] captured_tokens [0:131071];
    int        captured_count = 0;
    int        tlast_count = 0;
    int        inter_block_beats = 0;
    longint    cycle_counter = 0;
    longint    start_cycle = 0;
    longint    b00_done_cycle = 0;
    longint    b01_done_cycle = 0;
    bit        measuring = 0;

    always @(posedge ap_clk) begin
        if (ap_rst_n) begin
            cycle_counter <= cycle_counter + 1;
            if (mid_tvalid && mid_tready) begin
                inter_block_beats <= inter_block_beats + 1;
            end
            if (m_out_tvalid && m_out_tready) begin
                captured_tokens[captured_count] <= {6'd0, m_out_tlast[0], m_out_tuser[0], m_out_tdata[23:0]};
                captured_count <= captured_count + 1;
                if (m_out_tlast[0]) begin
                    tlast_count <= tlast_count + 1;
                end
            end
        end
    end

    // --- Main Simulation Sequence ---
    initial begin
        int fd_in, fd_out, fd_tel;
        int i, bytes_read;
        reg [7:0] lo_b, hi_b;
        reg [31:0] r_b00_words, r_b00_events, r_b00_ignored, r_b00_wraps, r_b00_status;
        reg [31:0] r_b01_events, r_b01_bins, r_b01_empty, r_b01_tokens, r_b01_status;
        reg [31:0] tok;
        longint rtl_cycles;
        real rtl_time_ms;

        $display("=====================================================================");
        $display(" Vivado 2022.2 XSim: Autonomous 2-Block Verilog RTL Pipeline Test    ");
        $display(" Block 00 (evt3_decoder.v) ==AXI4-Stream==> Block 01b (a2s_stream.v) ");
        $display("=====================================================================");

        // 1. Load raw 16-bit EVT3 binary input
        fd_in = $fopen(INPUT_BIN_PATH, "rb");
        if (fd_in == 0) begin
            $display("[ERROR] Cannot open %s", INPUT_BIN_PATH);
            $finish(1);
        end
        for (i = 0; i < NUM_WORDS; i = i + 1) begin
            bytes_read = $fread(lo_b, fd_in);
            bytes_read = $fread(hi_b, fd_in);
            input_words[i] = {hi_b, lo_b}; // little-endian uint16
        end
        $fclose(fd_in);
        $display("[RTL-TB] Loaded %0d raw 16-bit EVT3 words from Tagged_data slice.", NUM_WORDS);

        // 2. Reset sequence
        ap_rst_n = 1'b0;
        repeat (20) @(posedge ap_clk);
        ap_rst_n = 1'b1;
        repeat (10) @(posedge ap_clk);

        // 3. Program Block 01b (downstream first, exact MicroBlaze startup sequence!)
        b01_write(7'h10, 32'd1000); // bin_width_us = 1000 us (1 ms)
        b01_write(7'h18, 32'd0);    // origin_time_us[31:0] = 0
        b01_write(7'h1C, 32'd0);    // origin_time_us[63:32] = 0
        b01_write(7'h24, 32'd0);    // min_bins = 0
        b01_write(7'h2C, 32'd3);    // flags = AUTO_ORIGIN | CLOSE_FINAL_BIN
        b01_write(7'h04, 32'd1);    // GIE = 1
        b01_write(7'h08, 32'd1);    // IER = ap_done
        b01_write(7'h00, 32'd1);    // ap_start = 1

        // 4. Program Block 00 (upstream)
        b00_write(7'h10, 32'd3);    // flags = RESET_STATE | EMIT_END_PKT
        b00_write(7'h04, 32'd1);    // GIE = 1
        b00_write(7'h08, 32'd1);    // IER = ap_done
        start_cycle = cycle_counter;
        b00_write(7'h00, 32'd1);    // ap_start = 1

        $display("[RTL-TB] Both IPs started via AXI-Lite! Streaming 60,000 EVT3 words autonomously...");

        // 5. Stream all 60,000 raw 16-bit words into Block 00 with real AXI4-Stream handshake
        for (i = 0; i < NUM_WORDS; i = i + 1) begin
            s_words_tdata  <= input_words[i];
            s_words_tkeep  <= 2'b11;
            s_words_tstrb  <= 2'b11;
            s_words_tlast  <= (i == NUM_WORDS - 1) ? 1'b1 : 1'b0;
            s_words_tvalid <= 1'b1;
            do @(posedge ap_clk); while (!s_words_tready);
        end
        s_words_tvalid <= 1'b0;
        s_words_tlast  <= 1'b0;

        // 6. Wait for BOTH hardware interrupts (ap_done)
        while (!b00_irq) @(posedge ap_clk);
        b00_done_cycle = cycle_counter;

        while (!b01_irq) @(posedge ap_clk);
        b01_done_cycle = cycle_counter;

        repeat (10) @(posedge ap_clk);
        rtl_cycles  = b01_done_cycle - start_cycle;
        rtl_time_ms = (rtl_cycles * 10.0) / 1.0e6;

        // 7. Read back all 10 hardware telemetry registers via AXI-Lite
        b00_read(7'h18, r_b00_words);
        b00_read(7'h28, r_b00_events);
        b00_read(7'h38, r_b00_ignored);
        b00_read(7'h48, r_b00_wraps);
        b00_read(7'h58, r_b00_status);

        b01_read(7'h34, r_b01_events);
        b01_read(7'h44, r_b01_bins);
        b01_read(7'h54, r_b01_empty);
        b01_read(7'h64, r_b01_tokens);
        b01_read(7'h74, r_b01_status);

        $display("[RTL-TB] HARDWARE PIPELINE COMPLETED AUTONOMOUSLY!");
        $display("         RTL Latency   : %0d clock cycles @ 100 MHz (%.4f ms)", rtl_cycles, rtl_time_ms);
        $display("         Inter-Block   : %0d 64-bit AXI-Stream beats transferred", inter_block_beats);
        $display("         Block 00 Regs : words=%0d events=%0d ignored=%0d wraps=%0d status=%0d",
                 r_b00_words, r_b00_events, r_b00_ignored, r_b00_wraps, r_b00_status);
        $display("         Block 01 Regs : events=%0d bins=%0d empty=%0d tokens=%0d status=%0d",
                 r_b01_events, r_b01_bins, r_b01_empty, r_b01_tokens, r_b01_status);
        $display("         Captured Out  : %0d tokens (tlast_count=%0d)", captured_count, tlast_count);

        // 8. Save raw 32-bit packed hardware output tokens (little-endian) to file
        fd_out = $fopen(OUTPUT_BIN_PATH, "wb");
        if (fd_out == 0) begin
            $display("[ERROR] Cannot open %s for writing", OUTPUT_BIN_PATH);
            $finish(1);
        end
        for (i = 0; i < captured_count; i = i + 1) begin
            tok = captured_tokens[i];
            $fwrite(fd_out, "%c%c%c%c", tok[7:0], tok[15:8], tok[23:16], tok[31:24]);
        end
        $fclose(fd_out);

        // 9. Save RTL telemetry report
        fd_tel = $fopen(OUTPUT_TEL_PATH, "w");
        $fwrite(fd_tel, "sim_engine=Vivado_2022_2_XSim_Verilog_RTL\n");
        $fwrite(fd_tel, "clock_mhz=100.0\n");
        $fwrite(fd_tel, "rtl_clock_cycles=%0d\n", rtl_cycles);
        $fwrite(fd_tel, "rtl_b00_done_cycles=%0d\n", b00_done_cycle - start_cycle);
        $fwrite(fd_tel, "rtl_time_ms=%.6f\n", rtl_time_ms);
        $fwrite(fd_tel, "inter_block_axis_beats=%0d\n", inter_block_beats);
        $fwrite(fd_tel, "input_words16=%0d\n", NUM_WORDS);
        $fwrite(fd_tel, "bin_width_us=1000\n");
        $fwrite(fd_tel, "b00_words_consumed=%0d\n", r_b00_words);
        $fwrite(fd_tel, "b00_events_emitted=%0d\n", r_b00_events);
        $fwrite(fd_tel, "b00_ignored_words=%0d\n", r_b00_ignored);
        $fwrite(fd_tel, "b00_wrap_count=%0d\n", r_b00_wraps);
        $fwrite(fd_tel, "b00_status=%0d\n", r_b00_status);
        $fwrite(fd_tel, "b01_events_emitted=%0d\n", r_b01_events);
        $fwrite(fd_tel, "b01_bins_emitted=%0d\n", r_b01_bins);
        $fwrite(fd_tel, "b01_empty_bins_emitted=%0d\n", r_b01_empty);
        $fwrite(fd_tel, "b01_total_tokens=%0d\n", r_b01_tokens);
        $fwrite(fd_tel, "b01_status=%0d\n", r_b01_status);
        $fwrite(fd_tel, "stream_tokens_captured=%0d\n", captured_count);
        $fwrite(fd_tel, "tlast_count=%0d\n", tlast_count);
        $fclose(fd_tel);

        if (r_b00_status == 32'd5 && r_b01_status == 32'd0 &&
            r_b00_events == r_b01_events && captured_count == r_b01_tokens && tlast_count == 1) begin
            $display("[PASS] Vivado 2022.2 Verilog RTL 2-Block Pipeline Simulation PASSED!");
        end else begin
            $display("[FAIL] Structural check failed!");
        end

        $finish(0);
    end

endmodule

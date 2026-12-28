# ==============================================================================
# Project p-2027-148 — Integrated Streaming Pipeline on Matan's MicroBlaze Skeleton
# Pipeline: DDR (16-bit EVT3) -> AXI DMA -> evt3_decoder -> FIFO (64b)
#           -> async_to_sync_stream -> FIFO (24b+TUSER) -> M_AXIS_TO_AOC_V2
# Target: Ultra96-V2 (xczu3eg-sbva484-1-e), Vivado 2022.2, 100 MHz
# ==============================================================================
set proj_dir   "C:/fpga_build/sys_evt3_a2s_mb"
set ip_repo_00 "C:/Users/codac/Desktop/Antigravity_FPGA_Project/blocks/00_evt3_decoder/05_vivado_ip/ip_repo"
set ip_repo_01 "C:/Users/codac/Desktop/Antigravity_FPGA_Project/blocks/01b_async_to_sync_stream/05_vivado_ip/ip_repo"

create_project -force prj_sys_evt3_a2s_mb $proj_dir -part xczu3eg-sbva484-1-e

# Register BOTH Block 00 and Block 01b IP repositories
set_property ip_repo_paths [list $ip_repo_00 $ip_repo_01] [current_project]
update_ip_catalog -rebuild

create_bd_design "bd_streaming_mb_system"

# ------------------------------------------------------------------------------
# 1. Zynq UltraScale+ PS (Matan's Architecture: pl_clk0=100MHz, S_AXI_LPD DDR)
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:zynq_ultra_ps_e:3.4 zynq_ultra_ps_e_0
set_property -dict [list \
    CONFIG.PSU__USE__M_AXI_GP0 {0} \
    CONFIG.PSU__USE__M_AXI_GP1 {0} \
    CONFIG.PSU__USE__M_AXI_GP2 {0} \
    CONFIG.PSU__USE__S_AXI_GP6 {1} \
    CONFIG.PSU__SAXIGP6__DATA_WIDTH {64} \
    CONFIG.PSU__USE__IRQ0 {1} \
    CONFIG.PSU__CRL_APB__PL0_REF_CTRL__FREQMHZ {100} \
] [get_bd_cells zynq_ultra_ps_e_0]

# ------------------------------------------------------------------------------
# 2. MicroBlaze Soft Core + 64KB Local BRAM + MDM + INTC (Matan's Skeleton)
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:microblaze:11.0 microblaze_0
apply_bd_automation -rule xilinx.com:bd_rule:microblaze -config { \
    axi_intc {1} \
    axi_periph {Enabled} \
    cache {None} \
    clk {/zynq_ultra_ps_e_0/pl_clk0 (100 MHz)} \
    cores {1} \
    debug_module {Debug Only} \
    ecc {None} \
    local_mem {64KB} \
    preset {None} \
} [get_bd_cells microblaze_0]

set rst_cell [lindex [get_bd_cells -filter {VLNV =~ "*proc_sys_reset*"}] 0]
if { [llength [get_bd_nets -of_objects [get_bd_pins $rst_cell/ext_reset_in]]] == 0 } {
    connect_bd_net [get_bd_pins zynq_ultra_ps_e_0/pl_resetn0] [get_bd_pins $rst_cell/ext_reset_in]
}

# ------------------------------------------------------------------------------
# 3. Streaming Datapath: AXI DMA (MM2S 16b) -> evt3_decoder -> FIFO -> async_to_sync_stream -> FIFO
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:axi_dma:7.1 axi_dma_0
set_property -dict [list \
    CONFIG.c_include_sg {0} \
    CONFIG.c_include_s2mm {0} \
    CONFIG.c_include_mm2s {1} \
    CONFIG.c_m_axi_mm2s_data_width {32} \
    CONFIG.c_m_axis_mm2s_tdata_width {16} \
    CONFIG.c_mm2s_burst_size {64} \
    CONFIG.c_include_mm2s_dre {1} \
    CONFIG.c_sg_length_width {26} \
] [get_bd_cells axi_dma_0]

create_bd_cell -type ip -vlnv p2027_148:hls:evt3_decoder:1.0 evt3_decoder_0

create_bd_cell -type ip -vlnv xilinx.com:ip:axis_data_fifo:2.0 axis_fifo_evt3_to_a2s
set_property -dict [list \
    CONFIG.FIFO_DEPTH {512} \
    CONFIG.TDATA_NUM_BYTES {8} \
    CONFIG.TUSER_WIDTH {1} \
    CONFIG.HAS_TLAST {1} \
    CONFIG.HAS_TKEEP {1} \
    CONFIG.HAS_TSTRB {1} \
] [get_bd_cells axis_fifo_evt3_to_a2s]

create_bd_cell -type ip -vlnv p2027_148:hls:async_to_sync_stream:1.0 async_to_sync_stream_0

create_bd_cell -type ip -vlnv xilinx.com:ip:axis_data_fifo:2.0 axis_fifo_a2s_to_aoc
set_property -dict [list \
    CONFIG.FIFO_DEPTH {512} \
    CONFIG.TDATA_NUM_BYTES {3} \
    CONFIG.TUSER_WIDTH {1} \
    CONFIG.HAS_TLAST {1} \
    CONFIG.HAS_TKEEP {1} \
    CONFIG.HAS_TSTRB {1} \
] [get_bd_cells axis_fifo_a2s_to_aoc]

# Wire streaming chain end-to-end
connect_bd_intf_net [get_bd_intf_pins axi_dma_0/M_AXIS_MM2S] [get_bd_intf_pins evt3_decoder_0/s_axis_words]
connect_bd_intf_net [get_bd_intf_pins evt3_decoder_0/m_axis_events] [get_bd_intf_pins axis_fifo_evt3_to_a2s/S_AXIS]
connect_bd_intf_net [get_bd_intf_pins axis_fifo_evt3_to_a2s/M_AXIS] [get_bd_intf_pins async_to_sync_stream_0/s_axis_events]
connect_bd_intf_net [get_bd_intf_pins async_to_sync_stream_0/m_axis_out] [get_bd_intf_pins axis_fifo_a2s_to_aoc/S_AXIS]

# Expose final output port for Block 02 (aoc_v2_core)
make_bd_intf_pins_external -name M_AXIS_TO_AOC_V2 [get_bd_intf_pins axis_fifo_a2s_to_aoc/M_AXIS]

# Clocks & Resets for streaming blocks
foreach clk_pin {
    axi_dma_0/m_axi_mm2s_aclk
    evt3_decoder_0/ap_clk
    axis_fifo_evt3_to_a2s/s_axis_aclk
    async_to_sync_stream_0/ap_clk
    axis_fifo_a2s_to_aoc/s_axis_aclk
} {
    connect_bd_net [get_bd_pins zynq_ultra_ps_e_0/pl_clk0] [get_bd_pins $clk_pin]
}

foreach rst_pin {
    evt3_decoder_0/ap_rst_n
    axis_fifo_evt3_to_a2s/s_axis_aresetn
    async_to_sync_stream_0/ap_rst_n
    axis_fifo_a2s_to_aoc/s_axis_aresetn
} {
    connect_bd_net [get_bd_pins $rst_cell/peripheral_aresetn] [get_bd_pins $rst_pin]
}

# ------------------------------------------------------------------------------
# 4. AXI Timer (100 MHz, 10 ns resolution — for AT-03 Latency Profiling)
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:axi_timer:2.0 axi_timer_0

# ------------------------------------------------------------------------------
# 5. Control Plane (MicroBlaze AXI-Lite -> async_to_sync_stream, evt3_decoder, timer, dma)
# ------------------------------------------------------------------------------
foreach slave_if {
    async_to_sync_stream_0/s_axi_control
    evt3_decoder_0/s_axi_control
    axi_timer_0/S_AXI
    axi_dma_0/S_AXI_LITE
} {
    apply_bd_automation -rule xilinx.com:bd_rule:axi4 -config [list \
        Clk_master {/zynq_ultra_ps_e_0/pl_clk0 (100 MHz)} \
        Clk_slave {/zynq_ultra_ps_e_0/pl_clk0 (100 MHz)} \
        Clk_xbar {/zynq_ultra_ps_e_0/pl_clk0 (100 MHz)} \
        Master {/microblaze_0 (Periph)} \
        Slave "/$slave_if" \
        ddr_seg {Auto} \
        intc_ip {/microblaze_0_axi_periph} \
        master_apm {0} \
    ] [get_bd_intf_pins $slave_if]
}

# ------------------------------------------------------------------------------
# 6. Shared DDR Plane via SmartConnect -> Zynq S_AXI_LPD (Matan's Pattern!)
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:smartconnect:1.0 axi_smc
set_property -dict [list CONFIG.NUM_SI {2} CONFIG.NUM_MI {1}] [get_bd_cells axi_smc]

set num_mi [get_property CONFIG.NUM_MI [get_bd_cells microblaze_0_axi_periph]]
set_property -dict [list CONFIG.NUM_MI [expr {$num_mi + 1}]] [get_bd_cells microblaze_0_axi_periph]
set mb_ddr_mi    [format "M%02d_AXI"     $num_mi]
set mb_ddr_aclk  [format "M%02d_ACLK"    $num_mi]
set mb_ddr_arstn [format "M%02d_ARESETN" $num_mi]

connect_bd_net [get_bd_pins zynq_ultra_ps_e_0/pl_clk0] [get_bd_pins microblaze_0_axi_periph/$mb_ddr_aclk]
connect_bd_net [get_bd_pins $rst_cell/peripheral_aresetn] [get_bd_pins microblaze_0_axi_periph/$mb_ddr_arstn]

connect_bd_intf_net [get_bd_intf_pins microblaze_0_axi_periph/$mb_ddr_mi] [get_bd_intf_pins axi_smc/S00_AXI]
connect_bd_intf_net [get_bd_intf_pins axi_dma_0/M_AXI_MM2S] [get_bd_intf_pins axi_smc/S01_AXI]
connect_bd_intf_net [get_bd_intf_pins axi_smc/M00_AXI] [get_bd_intf_pins zynq_ultra_ps_e_0/S_AXI_LPD]

connect_bd_net [get_bd_pins zynq_ultra_ps_e_0/pl_clk0] [get_bd_pins axi_smc/aclk]
connect_bd_net [get_bd_pins $rst_cell/peripheral_aresetn] [get_bd_pins axi_smc/aresetn]
set lpd_clk_pin [get_bd_pins -of_objects [get_bd_cells zynq_ultra_ps_e_0] -filter {NAME =~ "*lpd*aclk*"}]
if { [llength $lpd_clk_pin] > 0 } {
    connect_bd_net [get_bd_pins zynq_ultra_ps_e_0/pl_clk0] $lpd_clk_pin
}

# ------------------------------------------------------------------------------
# 7. Interrupt Wiring (4 IRQs -> microblaze_0_xlconcat -> microblaze_0_axi_intc)
# ------------------------------------------------------------------------------
set_property -dict [list CONFIG.NUM_PORTS {4}] [get_bd_cells microblaze_0_xlconcat]
connect_bd_net [get_bd_pins async_to_sync_stream_0/interrupt] [get_bd_pins microblaze_0_xlconcat/In0]
connect_bd_net [get_bd_pins evt3_decoder_0/interrupt]         [get_bd_pins microblaze_0_xlconcat/In1]
connect_bd_net [get_bd_pins axi_dma_0/mm2s_introut]           [get_bd_pins microblaze_0_xlconcat/In2]
connect_bd_net [get_bd_pins axi_timer_0/interrupt]            [get_bd_pins microblaze_0_xlconcat/In3]

# ------------------------------------------------------------------------------
# 8. Address Map (Matching Matan's Exact 0xA0000000+ Convention)
# ------------------------------------------------------------------------------
assign_bd_address

catch { set_property offset 0xA0000000 [get_bd_addr_segs {microblaze_0/Data/SEG_async_to_sync_stream_0_Reg}] }
catch { set_property offset 0xA0010000 [get_bd_addr_segs {microblaze_0/Data/SEG_evt3_decoder_0_Reg}] }
catch { set_property offset 0xA0020000 [get_bd_addr_segs {microblaze_0/Data/SEG_axi_timer_0_Reg}] }
catch { set_property offset 0xA0030000 [get_bd_addr_segs {microblaze_0/Data/SEG_microblaze_0_axi_intc_Reg}] }
catch { set_property offset 0xA0040000 [get_bd_addr_segs {microblaze_0/Data/SEG_axi_dma_0_Reg}] }

foreach seg [get_bd_addr_segs -of_objects [get_bd_addr_spaces axi_dma_0/Data_MM2S]] {
    if { ![string match "*DDR_LOW*" $seg] } {
        catch { exclude_bd_addr_seg $seg }
    }
}

set pl_freq [get_property CONFIG.FREQ_HZ [get_bd_pins zynq_ultra_ps_e_0/pl_clk0]]
set_property CONFIG.FREQ_HZ $pl_freq [get_bd_intf_ports M_AXIS_TO_AOC_V2]

regenerate_bd_layout
validate_bd_design
save_bd_design

make_wrapper -files [get_files $proj_dir/prj_sys_evt3_a2s_mb.srcs/sources_1/bd/bd_streaming_mb_system/bd_streaming_mb_system.bd] -top
add_files -norecurse $proj_dir/prj_sys_evt3_a2s_mb.gen/sources_1/bd/bd_streaming_mb_system/hdl/bd_streaming_mb_system_wrapper.v
update_compile_order -fileset sources_1

puts ">>> SUCCESS: bd_streaming_mb_system validated and saved cleanly!"

# ==============================================================================
# Project p-2027-148 — Avnet Ultra96-V2 Physical EVB Loopback System
# Datapath: DDR (16b EVT3) -> AXI DMA MM2S -> evt3_decoder -> FIFO (64b)
#           -> async_to_sync_stream -> FIFO (24b+TUSER) -> axis_24u_to_32_packer
#           -> AXI DMA S2MM -> DDR (32b packed tokens)
# Control:  Zynq PS Cortex-A53 via M_AXI_HPM0_LPD (0x80000000+) — JTAG & PYNQ ready!
# Target:   Avnet Ultra96-V2 (xczu3eg-sbva484-1-e), Vivado 2022.2, 100 MHz
# ==============================================================================
set proj_dir    "C:/fpga_build/ultra96v2_evb_loopback"
set repo_root   "C:/p2027_148"
set out_dir     "$repo_root/tests/02_ultra96v2_onboard_evb_test/01_bitstream"
set packer_rtl  "$repo_root/hw/vivado_bd/ultra96v2_loopback_evb/axis_24u_to_32_packer.v"
set ip_repo_00  "C:/Users/codac/Desktop/Antigravity_FPGA_Project/blocks/00_evt3_decoder/05_vivado_ip/ip_repo"
set ip_repo_01  "C:/Users/codac/Desktop/Antigravity_FPGA_Project/blocks/01b_async_to_sync_stream/05_vivado_ip/ip_repo"

file mkdir $out_dir

create_project -force prj_u96v2_evb_loopback $proj_dir -part xczu3eg-sbva484-1-e
set_property ip_repo_paths [list $ip_repo_00 $ip_repo_01] [current_project]
update_ip_catalog -rebuild

# Add our zero-latency 24b+TUSER -> 32b loopback packer RTL
add_files -norecurse $packer_rtl
update_compile_order -fileset sources_1

create_bd_design "bd_u96v2_evb_loopback"

# ------------------------------------------------------------------------------
# 1. Zynq UltraScale+ PS (Avnet Ultra96-V2 LPDDR4 + 100 MHz PL + HPM0_LPD + HP0_FPD)
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:zynq_ultra_ps_e:3.4 zynq_ultra_ps_e_0
set_property -dict [list \
    CONFIG.PSU__CRF_APB__DDR_CTRL__FREQMHZ {533} \
    CONFIG.PSU__CRF_APB__DDR_CTRL__SRCSEL {DPLL} \
    CONFIG.PSU__DDRC__ADDR_MIRROR {1} \
    CONFIG.PSU__DDRC__BRC_MAPPING {ROW_BANK_COL} \
    CONFIG.PSU__DDRC__BUS_WIDTH {32 Bit} \
    CONFIG.PSU__DDRC__CLOCK_STOP_EN {0} \
    CONFIG.PSU__DDRC__DEVICE_CAPACITY {16384 MBits} \
    CONFIG.PSU__DDRC__DM_DBI {DM_NO_DBI} \
    CONFIG.PSU__DDRC__DQMAP_0_3 {0} \
    CONFIG.PSU__DDRC__DQMAP_12_15 {0} \
    CONFIG.PSU__DDRC__DQMAP_16_19 {0} \
    CONFIG.PSU__DDRC__DQMAP_20_23 {0} \
    CONFIG.PSU__DDRC__DQMAP_24_27 {0} \
    CONFIG.PSU__DDRC__DQMAP_28_31 {0} \
    CONFIG.PSU__DDRC__DQMAP_32_35 {0} \
    CONFIG.PSU__DDRC__DQMAP_36_39 {0} \
    CONFIG.PSU__DDRC__DQMAP_40_43 {0} \
    CONFIG.PSU__DDRC__DQMAP_44_47 {0} \
    CONFIG.PSU__DDRC__DQMAP_48_51 {0} \
    CONFIG.PSU__DDRC__DQMAP_4_7 {0} \
    CONFIG.PSU__DDRC__DQMAP_52_55 {0} \
    CONFIG.PSU__DDRC__DQMAP_56_59 {0} \
    CONFIG.PSU__DDRC__DQMAP_60_63 {0} \
    CONFIG.PSU__DDRC__DQMAP_64_67 {0} \
    CONFIG.PSU__DDRC__DQMAP_68_71 {0} \
    CONFIG.PSU__DDRC__DQMAP_8_11 {0} \
    CONFIG.PSU__DDRC__DRAM_WIDTH {32 Bits} \
    CONFIG.PSU__DDRC__ECC {Disabled} \
    CONFIG.PSU__DDRC__ENABLE_DP_SWITCH {1} \
    CONFIG.PSU__DDRC__ENABLE_LP4_HAS_ECC_COMP {0} \
    CONFIG.PSU__DDRC__LPDDR4_T_REF_RANGE {High (95 Max)} \
    CONFIG.PSU__DDRC__MEMORY_TYPE {LPDDR 4} \
    CONFIG.PSU__DDRC__PER_BANK_REFRESH {0} \
    CONFIG.PSU__DDRC__PHY_DBI_MODE {0} \
    CONFIG.PSU__DDRC__RANK_ADDR_COUNT {0} \
    CONFIG.PSU__DDRC__ROW_ADDR_COUNT {16} \
    CONFIG.PSU__DDRC__SPEED_BIN {LPDDR4_1066} \
    CONFIG.PSU__DDRC__STATIC_RD_MODE {0} \
    CONFIG.PSU__DDRC__TRAIN_DATA_EYE {1} \
    CONFIG.PSU__DDRC__TRAIN_READ_GATE {1} \
    CONFIG.PSU__DDRC__TRAIN_WRITE_LEVEL {1} \
    CONFIG.PSU__DDRC__T_FAW {40.0} \
    CONFIG.PSU__DDRC__T_RAS_MIN {42} \
    CONFIG.PSU__DDRC__T_RC {63} \
    CONFIG.PSU__DDRC__T_RCD {10} \
    CONFIG.PSU__DDRC__T_RP {12} \
    CONFIG.PSU__DDRC__VENDOR_PART {OTHERS} \
    CONFIG.PSU__DDRC__VREF {0} \
    CONFIG.PSU__PSS_REF_CLK__FREQMHZ {33.333333} \
    CONFIG.PSU__USE__M_AXI_GP0 {0} \
    CONFIG.PSU__USE__M_AXI_GP1 {0} \
    CONFIG.PSU__USE__M_AXI_GP2 {1} \
    CONFIG.PSU__MAXIGP2__DATA_WIDTH {32} \
    CONFIG.PSU__USE__S_AXI_GP2 {1} \
    CONFIG.PSU__SAXIGP2__DATA_WIDTH {64} \
    CONFIG.PSU__USE__S_AXI_GP6 {0} \
    CONFIG.PSU__USE__IRQ0 {1} \
    CONFIG.PSU__CRL_APB__PL0_REF_CTRL__FREQMHZ {100} \
] [get_bd_cells zynq_ultra_ps_e_0]

# Processor System Reset for 100 MHz pl_clk0
create_bd_cell -type ip -vlnv xilinx.com:ip:proc_sys_reset:5.0 rst_ps8_100M
connect_bd_net [get_bd_pins zynq_ultra_ps_e_0/pl_clk0] [get_bd_pins rst_ps8_100M/slowest_sync_clk]
connect_bd_net [get_bd_pins zynq_ultra_ps_e_0/pl_resetn0] [get_bd_pins rst_ps8_100M/ext_reset_in]

# ------------------------------------------------------------------------------
# 2. AXI DMA (MM2S 16-bit + S2MM 32-bit, Direct Register Mode, 64 MB max)
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:axi_dma:7.1 axi_dma_0
set_property -dict [list \
    CONFIG.c_include_sg {0} \
    CONFIG.c_include_mm2s {1} \
    CONFIG.c_m_axi_mm2s_data_width {32} \
    CONFIG.c_m_axis_mm2s_tdata_width {16} \
    CONFIG.c_mm2s_burst_size {64} \
    CONFIG.c_include_mm2s_dre {1} \
    CONFIG.c_include_s2mm {1} \
    CONFIG.c_m_axi_s2mm_data_width {32} \
    CONFIG.c_s_axis_s2mm_tdata_width {32} \
    CONFIG.c_s2mm_burst_size {64} \
    CONFIG.c_include_s2mm_dre {1} \
    CONFIG.c_sg_length_width {26} \
] [get_bd_cells axi_dma_0]

# ------------------------------------------------------------------------------
# 3. Streaming Pipeline: Block 00 -> FIFO -> Block 01b -> FIFO -> 32b Packer
# ------------------------------------------------------------------------------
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

create_bd_cell -type module -reference axis_24u_to_32_packer axis_24u_to_32_packer_0

# Wire end-to-end streaming loopback chain
connect_bd_intf_net [get_bd_intf_pins axi_dma_0/M_AXIS_MM2S] [get_bd_intf_pins evt3_decoder_0/s_axis_words]
connect_bd_intf_net [get_bd_intf_pins evt3_decoder_0/m_axis_events] [get_bd_intf_pins axis_fifo_evt3_to_a2s/S_AXIS]
connect_bd_intf_net [get_bd_intf_pins axis_fifo_evt3_to_a2s/M_AXIS] [get_bd_intf_pins async_to_sync_stream_0/s_axis_events]
connect_bd_intf_net [get_bd_intf_pins async_to_sync_stream_0/m_axis_out] [get_bd_intf_pins axis_fifo_a2s_to_aoc/S_AXIS]
connect_bd_intf_net [get_bd_intf_pins axis_fifo_a2s_to_aoc/M_AXIS] [get_bd_intf_pins axis_24u_to_32_packer_0/s_axis]
connect_bd_intf_net [get_bd_intf_pins axis_24u_to_32_packer_0/m_axis] [get_bd_intf_pins axi_dma_0/S_AXIS_S2MM]

# ------------------------------------------------------------------------------
# 4. AXI Timer (100 MHz, 10 ns resolution — Hardware Latency Counter)
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:axi_timer:2.0 axi_timer_0

# ------------------------------------------------------------------------------
# 5. Control Plane: Zynq PS M_AXI_HPM0_LPD -> AXI Interconnect -> 4 Slaves
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:axi_interconnect:2.1 ps8_axi_periph
set_property -dict [list CONFIG.NUM_SI {1} CONFIG.NUM_MI {4}] [get_bd_cells ps8_axi_periph]

connect_bd_intf_net [get_bd_intf_pins zynq_ultra_ps_e_0/M_AXI_HPM0_LPD] [get_bd_intf_pins ps8_axi_periph/S00_AXI]
connect_bd_intf_net [get_bd_intf_pins ps8_axi_periph/M00_AXI] [get_bd_intf_pins async_to_sync_stream_0/s_axi_control]
connect_bd_intf_net [get_bd_intf_pins ps8_axi_periph/M01_AXI] [get_bd_intf_pins evt3_decoder_0/s_axi_control]
connect_bd_intf_net [get_bd_intf_pins ps8_axi_periph/M02_AXI] [get_bd_intf_pins axi_timer_0/S_AXI]
connect_bd_intf_net [get_bd_intf_pins ps8_axi_periph/M03_AXI] [get_bd_intf_pins axi_dma_0/S_AXI_LITE]

# ------------------------------------------------------------------------------
# 6. High-Performance DDR Plane: AXI DMA (MM2S + S2MM) -> SmartConnect -> S_AXI_HP0_FPD
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:smartconnect:1.0 axi_smc
set_property -dict [list CONFIG.NUM_SI {2} CONFIG.NUM_MI {1}] [get_bd_cells axi_smc]

connect_bd_intf_net [get_bd_intf_pins axi_dma_0/M_AXI_MM2S] [get_bd_intf_pins axi_smc/S00_AXI]
connect_bd_intf_net [get_bd_intf_pins axi_dma_0/M_AXI_S2MM] [get_bd_intf_pins axi_smc/S01_AXI]
connect_bd_intf_net [get_bd_intf_pins axi_smc/M00_AXI] [get_bd_intf_pins zynq_ultra_ps_e_0/S_AXI_HP0_FPD]

# ------------------------------------------------------------------------------
# 7. Clocks & Resets (All unified on 100 MHz pl_clk0)
# ------------------------------------------------------------------------------
foreach clk_pin {
    zynq_ultra_ps_e_0/maxihpm0_lpd_aclk
    zynq_ultra_ps_e_0/saxihp0_fpd_aclk
    axi_dma_0/s_axi_lite_aclk
    axi_dma_0/m_axi_mm2s_aclk
    axi_dma_0/m_axi_s2mm_aclk
    evt3_decoder_0/ap_clk
    axis_fifo_evt3_to_a2s/s_axis_aclk
    async_to_sync_stream_0/ap_clk
    axis_fifo_a2s_to_aoc/s_axis_aclk
    axis_24u_to_32_packer_0/aclk
    axi_timer_0/s_axi_aclk
    axi_smc/aclk
    ps8_axi_periph/ACLK
    ps8_axi_periph/S00_ACLK
    ps8_axi_periph/M00_ACLK
    ps8_axi_periph/M01_ACLK
    ps8_axi_periph/M02_ACLK
    ps8_axi_periph/M03_ACLK
} {
    connect_bd_net [get_bd_pins zynq_ultra_ps_e_0/pl_clk0] [get_bd_pins $clk_pin]
}

foreach rst_pin {
    axi_dma_0/axi_resetn
    evt3_decoder_0/ap_rst_n
    axis_fifo_evt3_to_a2s/s_axis_aresetn
    async_to_sync_stream_0/ap_rst_n
    axis_fifo_a2s_to_aoc/s_axis_aresetn
    axis_24u_to_32_packer_0/aresetn
    axi_timer_0/s_axi_aresetn
    axi_smc/aresetn
    ps8_axi_periph/ARESETN
    ps8_axi_periph/S00_ARESETN
    ps8_axi_periph/M00_ARESETN
    ps8_axi_periph/M01_ARESETN
    ps8_axi_periph/M02_ARESETN
    ps8_axi_periph/M03_ARESETN
} {
    connect_bd_net [get_bd_pins rst_ps8_100M/peripheral_aresetn] [get_bd_pins $rst_pin]
}

# ------------------------------------------------------------------------------
# 8. Interrupts -> Zynq PS pl_ps_irq0 (for PYNQ / Linux readiness)
# ------------------------------------------------------------------------------
create_bd_cell -type ip -vlnv xilinx.com:ip:xlconcat:2.1 xlconcat_irq
set_property -dict [list CONFIG.NUM_PORTS {5}] [get_bd_cells xlconcat_irq]
connect_bd_net [get_bd_pins async_to_sync_stream_0/interrupt] [get_bd_pins xlconcat_irq/In0]
connect_bd_net [get_bd_pins evt3_decoder_0/interrupt]         [get_bd_pins xlconcat_irq/In1]
connect_bd_net [get_bd_pins axi_dma_0/mm2s_introut]           [get_bd_pins xlconcat_irq/In2]
connect_bd_net [get_bd_pins axi_dma_0/s2mm_introut]           [get_bd_pins xlconcat_irq/In3]
connect_bd_net [get_bd_pins axi_timer_0/interrupt]            [get_bd_pins xlconcat_irq/In4]
connect_bd_net [get_bd_pins xlconcat_irq/dout]                [get_bd_pins zynq_ultra_ps_e_0/pl_ps_irq0]

# ------------------------------------------------------------------------------
# 9. Address Map (Clean 0x80000000+ LPD Peripheral Space)
# ------------------------------------------------------------------------------
assign_bd_address

set_property offset 0x80040000 [get_bd_addr_segs {zynq_ultra_ps_e_0/Data/SEG_axi_dma_0_Reg}]
set_property offset 0x80000000 [get_bd_addr_segs {zynq_ultra_ps_e_0/Data/SEG_async_to_sync_stream_0_Reg}]
set_property offset 0x80010000 [get_bd_addr_segs {zynq_ultra_ps_e_0/Data/SEG_evt3_decoder_0_Reg}]
set_property offset 0x80020000 [get_bd_addr_segs {zynq_ultra_ps_e_0/Data/SEG_axi_timer_0_Reg}]

# Restrict DMA address spaces to DDR_LOW only
foreach space {axi_dma_0/Data_MM2S axi_dma_0/Data_S2MM} {
    foreach seg [get_bd_addr_segs -of_objects [get_bd_addr_spaces $space]] {
        if { ![string match "*DDR_LOW*" $seg] } {
            catch { exclude_bd_addr_seg $seg }
        }
    }
}

regenerate_bd_layout
validate_bd_design
save_bd_design

# Create HDL wrapper
set bd_file [get_files $proj_dir/prj_u96v2_evb_loopback.srcs/sources_1/bd/bd_u96v2_evb_loopback/bd_u96v2_evb_loopback.bd]
make_wrapper -files $bd_file -top
add_files -norecurse $proj_dir/prj_u96v2_evb_loopback.gen/sources_1/bd/bd_u96v2_evb_loopback/hdl/bd_u96v2_evb_loopback_wrapper.v
update_compile_order -fileset sources_1

puts ">>> BD VALIDATED! Launching Synthesis + Implementation + Bitstream (8 jobs)..."
launch_runs impl_1 -to_step write_bitstream -jobs 8
wait_on_run impl_1

set impl_status [get_property STATUS [get_runs impl_1]]
puts ">>> impl_1 STATUS: $impl_status"
if { ![string match "*Complete*" $impl_status] } {
    puts "ERROR: Implementation/Bitstream failed!"
    exit 1
}

# Export XSA (with bitstream) and copy artifacts to test folder
write_hw_platform -fixed -include_bit -force -file "$out_dir/ultra96v2_evt3_a2s_loopback.xsa"
file copy -force "$proj_dir/prj_u96v2_evb_loopback.runs/impl_1/bd_u96v2_evb_loopback_wrapper.bit" "$out_dir/ultra96v2_evt3_a2s_loopback.bit"
file copy -force "$proj_dir/prj_u96v2_evb_loopback.gen/sources_1/bd/bd_u96v2_evb_loopback/hw_handoff/bd_u96v2_evb_loopback.hwh" "$out_dir/ultra96v2_evt3_a2s_loopback.hwh"

# Open implemented design and generate clean utilization + timing reports
open_run impl_1
report_utilization -file "$out_dir/impl_utilization.rpt"
report_utilization -hierarchical -hierarchical_depth 2 -file "$out_dir/impl_utilization_hier.rpt"
report_timing_summary -delay_type min_max -report_unconstrained -check_timing_verbose -max_paths 10 -file "$out_dir/impl_timing_summary.rpt"
report_power -file "$out_dir/impl_power.rpt"

puts ">>> ALL DONE! Bitstream, XSA, HWH, and Implementation Reports saved to $out_dir"
exit 0

# Headless Vivado 2022.2 Block Design integration & validation for Block #1
# Instantiates async_to_sync_ddr_reader with 100 MHz clock, AXI4-MM DDR master,
# AXI4-Stream output, AXI4-Lite control, and interrupt output.

set repo_root   [file normalize [file join [file dirname [info script]] .. .. ..]]
set work_dir    [file join $repo_root work block1_async_to_sync]
set ip_repo     [file join $work_dir hls_proj sol_100mhz impl ip]
set viv_proj    [file join $work_dir vivado_bd_test]

file delete -force $viv_proj
create_project block1_bd_test $viv_proj -part xczu3eg-sbva484-1-e -force

set_property ip_repo_paths [list $ip_repo] [current_project]
update_ip_catalog -rebuild

create_bd_design "block1_bd"
set ip_cell [create_bd_cell -type ip -vlnv bgu.p2027_148:hls:async_to_sync_ddr_reader:1.0 async_to_sync_0]

# Expose all Block #1 interfaces cleanly
make_bd_pins_external [get_bd_pins $ip_cell/ap_clk]
make_bd_pins_external [get_bd_pins $ip_cell/ap_rst_n]
make_bd_pins_external [get_bd_pins $ip_cell/interrupt]
make_bd_intf_pins_external [get_bd_intf_pins $ip_cell/s_axi_control]
make_bd_intf_pins_external [get_bd_intf_pins $ip_cell/m_axi_gmem_in]
make_bd_intf_pins_external [get_bd_intf_pins $ip_cell/m_axis_out]

# Configure 100 MHz clock and associated interfaces
set_property CONFIG.FREQ_HZ 100000000 [get_bd_ports ap_clk_0]
set_property CONFIG.ASSOCIATED_BUSIF {s_axi_control_0:m_axi_gmem_in_0:m_axis_out_0} [get_bd_ports ap_clk_0]
set_property CONFIG.ASSOCIATED_RESET {ap_rst_n_0} [get_bd_ports ap_clk_0]

assign_bd_address
validate_bd_design
save_bd_design

puts "VIVADO BD VALIDATION PASS: async_to_sync_0 (Block #1) instantiated and validated at 100 MHz."
close_project
exit

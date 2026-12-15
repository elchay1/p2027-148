# Headless Vivado 2022.2 integration test for sanity_event_binner IP
# Proves automated IP repo registration + Block Design instantiation + validation

set repo_root   [file normalize [file join [file dirname [info script]] .. .. ..]]
set work_dir    [file join $repo_root work sanity_demo]
set ip_repo     [file join $work_dir hls_proj sol_100mhz impl ip]
set viv_proj    [file join $work_dir vivado_bd_test]

file delete -force $viv_proj
create_project sanity_bd_test $viv_proj -part xczu3eg-sbva484-1-e -force

# Register exported HLS IP repository
set_property ip_repo_paths [list $ip_repo] [current_project]
update_ip_catalog -rebuild

# Create Block Design and instantiate our HLS IP
create_bd_design "sanity_bd"
set ip_cell [create_bd_cell -type ip -vlnv bgu.p2027_148:hls:sanity_event_binner:1.0 sanity_event_binner_0]

# Expose external Clock, Reset, AXI-Lite control, and AXI-Stream ports
make_bd_pins_external [get_bd_pins $ip_cell/ap_clk]
make_bd_pins_external [get_bd_pins $ip_cell/ap_rst_n]
make_bd_pins_external [get_bd_pins $ip_cell/interrupt]
make_bd_intf_pins_external [get_bd_intf_pins $ip_cell/s_axi_control]
make_bd_intf_pins_external [get_bd_intf_pins $ip_cell/s_axis_in]
make_bd_intf_pins_external [get_bd_intf_pins $ip_cell/m_axis_out]

# Match clock frequency property to 100 MHz
set_property CONFIG.FREQ_HZ 100000000 [get_bd_ports ap_clk_0]
set_property CONFIG.ASSOCIATED_BUSIF {s_axi_control_0:s_axis_in_0:m_axis_out_0} [get_bd_ports ap_clk_0]
set_property CONFIG.ASSOCIATED_RESET {ap_rst_n_0} [get_bd_ports ap_clk_0]

assign_bd_address
validate_bd_design
save_bd_design

puts "VIVADO BD VALIDATION PASS: sanity_event_binner_0 instantiated and validated at 100 MHz."
close_project
exit

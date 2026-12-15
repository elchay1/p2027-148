# Headless Vitis HLS 2022.2 flow for hw/sanity_demo (sanity_event_binner)
# Invoked from C:\p2027_148\work\sanity_demo\

set repo_root   [file normalize [file join [file dirname [info script]] .. .. ..]]
set src_dir     [file join $repo_root hw sanity_demo src]
set tb_dir      [file join $repo_root hw sanity_demo tb]
set vec_dir     [file join $repo_root work sanity_demo vectors]
set ip_out_zip  [file join $repo_root work sanity_demo ip sanity_event_binner.zip]

file mkdir [file dirname $ip_out_zip]

open_project -reset hls_proj
set_top sanity_event_binner

add_files [file join $src_dir sanity_event_binner.cpp]
add_files [file join $src_dir sanity_event_binner.h]
add_files -tb [file join $tb_dir tb_sanity_event_binner.cpp]

open_solution -reset "sol_100mhz" -flow_target vivado
set_part {xczu3eg-sbva484-1-e}
create_clock -period 10 -name default

set in_vec   [file join $vec_dir input_vectors.txt]
set exp_vec  [file join $vec_dir golden_expected.txt]
set hw_out   [file join $vec_dir hw_csim_out.txt]
set hw_stat  [file join $vec_dir hw_csim_status.json]

# 1. C Simulation
csim_design -clean -argv [list $in_vec $exp_vec $hw_out $hw_stat]

# 2. C Synthesis (100 MHz target)
csynth_design

# 3. Export Vivado IP Catalog package
export_design -rtl verilog -format ip_catalog \
    -vendor bgu.p2027_148 -library hls -version 1.0 \
    -description "Sanity Demo AXI4-Stream Event Binner (2022.2)" \
    -output $ip_out_zip

exit

# Headless Vitis HLS 2022.2 flow for Block #1 (async_to_sync_ddr_reader)
# Runs: C-Sim -> C-Synth (100 MHz, xczu3eg) -> Verilog RTL Co-Sim -> Export IP

set repo_root   [file normalize [file join [file dirname [info script]] .. .. ..]]
set src_dir     [file join $repo_root hw block1_async_to_sync src]
set tb_dir      [file join $repo_root hw block1_async_to_sync tb]
set vec_dir     [file join $repo_root work block1_async_to_sync vectors]
set ip_out_zip  [file join $repo_root work block1_async_to_sync ip async_to_sync_ddr_reader.zip]

file mkdir [file dirname $ip_out_zip]

open_project -reset hls_proj
set_top async_to_sync_ddr_reader

add_files [file join $src_dir async_to_sync_ddr_reader.cpp]
add_files [file join $src_dir async_to_sync_ddr_reader.h]
add_files -tb [file join $tb_dir tb_async_to_sync.cpp]

open_solution -reset "sol_100mhz" -flow_target vivado
set_part {xczu3eg-sbva484-1-e}
create_clock -period 10 -name default

# 1. C Simulation (all 6 test cases)
csim_design -clean -argv [list $vec_dir "csim"]

# 2. C Synthesis (100 MHz target)
csynth_design

# 3. Verilog RTL Co-Simulation (verifies actual synthesized AXI4-MM + AXI4-Stream + AXI-Lite RTL!)
cosim_design -rtl verilog -argv [list $vec_dir "cosim"]

# 4. Export Vivado IP Catalog package
export_design -rtl verilog -format ip_catalog \
    -vendor bgu.p2027_148 -library hls -version 1.0 \
    -description "Block 1: Async-to-Sync DDR Event Reader (1 ms TUSER Closing Tick, 2022.2)" \
    -output $ip_out_zip

exit

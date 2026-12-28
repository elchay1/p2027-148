set script_dir  [file dirname [file normalize [info script]]]
set hls_dir     [file normalize "$script_dir/.."]
set block_dir   [file normalize "$hls_dir/.."]
set proj_root   [file normalize "$block_dir/../.."]
set spec_dir    "$proj_root/blocks/01_async_to_sync/01_spec"
set vec_dir     "$proj_root/blocks/01_async_to_sync/02_golden_model/test_vectors"
set ip_repo_dir "$block_dir/05_vivado_ip/ip_repo"
set rpt_dir     "$block_dir/05_vivado_ip/reports"

file mkdir $ip_repo_dir
file mkdir $rpt_dir

set mode "all"
if { [info exists ::argc] && $::argc > 0 } {
    foreach a $::argv {
        if { $a in {csim csynth cosim export all} } {
            set mode $a
        }
    }
}

open_project prj_a2s_stream
set_top async_to_sync_stream
add_files "$hls_dir/src/async_to_sync_stream.cpp" -cflags "-I$spec_dir"
add_files "$hls_dir/src/async_to_sync_stream.h"
add_files -tb "$hls_dir/tb/tb_async_to_sync_stream.cpp" -cflags "-I$spec_dir -I$hls_dir/src"

open_solution "sol_ultra96v2" -flow_target vivado
set_part {xczu3eg-sbva484-1-e}
create_clock -period 10.0 -name default

if { $mode eq "csim" || $mode eq "all" } {
    csim_design -clean -argv "$vec_dir"
}
if { $mode eq "csynth" || $mode eq "all" } {
    csynth_design
    file copy -force "prj_a2s_stream/sol_ultra96v2/syn/report/async_to_sync_stream_csynth.rpt" "$rpt_dir/async_to_sync_stream_csynth.rpt"
}
if { $mode eq "cosim" || $mode eq "all" } {
    cosim_design -rtl verilog -argv "$vec_dir"
    file copy -force "prj_a2s_stream/sol_ultra96v2/sim/report/async_to_sync_stream_cosim.rpt" "$rpt_dir/async_to_sync_stream_cosim.rpt"
}
if { $mode eq "export" || $mode eq "all" } {
    export_design -rtl verilog -format ip_catalog \
        -output "$ip_repo_dir/async_to_sync_stream.zip" \
        -vendor "p2027_148" -library "hls" -version "1.0" \
        -display_name "async_to_sync_stream" \
        -description "Block 01b: Streaming 64-bit Event to 1ms Binned AXI4-Stream + Empty-Tick Generator"
    file copy -force "prj_a2s_stream/sol_ultra96v2/impl/ip/drivers/async_to_sync_stream_v1_0/src/xasync_to_sync_stream_hw.h" "$rpt_dir/xasync_to_sync_stream_hw.h"
}
exit

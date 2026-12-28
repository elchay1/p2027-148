# Vitis HLS 2022.2 Tcl Script: Autonomous 2-Block Pipeline on Real Tagged_data RAW
# Usage: vitis_hls -f run_hls_real_test.tcl [csim|csynth|cosim|all]

set mode "all"
foreach a $::argv {
    if {$a in {csim csynth cosim all}} {
        set mode $a
    }
}

set proj_root "C:/Users/codac/Desktop/Antigravity_FPGA_Project"
set test_root "$proj_root/tests/01_real_raw_pipeline_test"
set build_dir "C:/fpga_build/test_real_raw_pipeline"

file mkdir $build_dir
file mkdir "$test_root/03_outputs"
file mkdir "$test_root/03_outputs/vitis_hls_reports"
cd $build_dir

open_project -reset prj_real_raw_pipeline
set_top evt3_a2s_pipeline

set inc_flags "-I$proj_root/blocks/00_evt3_decoder/01_spec -I$proj_root/blocks/00_evt3_decoder/03_hls/src -I$proj_root/blocks/01_async_to_sync/01_spec -I$proj_root/blocks/01b_async_to_sync_stream/03_hls/src -I$test_root/02_hls_pipeline/src"

# Add exact verified source files of Block 00, Block 01b, and the DATAFLOW pipeline wrapper
add_files "$proj_root/blocks/00_evt3_decoder/03_hls/src/evt3_decoder.cpp" -cflags $inc_flags
add_files "$proj_root/blocks/01b_async_to_sync_stream/03_hls/src/async_to_sync_stream.cpp" -cflags $inc_flags
add_files "$test_root/02_hls_pipeline/src/evt3_a2s_pipeline.cpp" -cflags $inc_flags

# Add real-data testbench
add_files -tb "$test_root/02_hls_pipeline/tb/tb_real_raw_pipeline.cpp" -cflags $inc_flags

open_solution -reset "sol_ultra96v2" -flow_target vivado
set_part {xczu3eg-sbva484-1-e}
create_clock -period 10.0 -name default

puts "================================================================"
puts " Running Vitis HLS 2022.2 Real RAW Pipeline Test (mode=$mode)"
puts "================================================================"

if {$mode eq "csim" || $mode eq "all"} {
    csim_design -clean
}

if {$mode eq "csynth" || $mode eq "all"} {
    csynth_design
    set rpt_src "$build_dir/prj_real_raw_pipeline/sol_ultra96v2/syn/report/evt3_a2s_pipeline_csynth.rpt"
    if {[file exists $rpt_src]} {
        file copy -force $rpt_src "$test_root/03_outputs/vitis_hls_reports/evt3_a2s_pipeline_csynth.rpt"
    }
}

if {$mode eq "cosim" || $mode eq "all"} {
    cosim_design -rtl verilog -trace_level none
    set cosim_rpt "$build_dir/prj_real_raw_pipeline/sol_ultra96v2/sim/report/evt3_a2s_pipeline_cosim.rpt"
    if {[file exists $cosim_rpt]} {
        file copy -force $cosim_rpt "$test_root/03_outputs/vitis_hls_reports/evt3_a2s_pipeline_cosim.rpt"
    }
}

exit

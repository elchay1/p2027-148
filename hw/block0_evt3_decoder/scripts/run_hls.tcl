# ============================================================================
# Vitis HLS 2022.2 Build Script for Block 00: evt3_decoder
# Target Device: xczu3eg-sbva484-1-e (Ultra96-V2)
# Target Clock : 100 MHz (10.0 ns)
#
# Usage:
#   vitis_hls -f run_hls.tcl -tclargs csim
#   vitis_hls -f run_hls.tcl -tclargs csynth
#   vitis_hls -f run_hls.tcl -tclargs cosim
#   vitis_hls -f run_hls.tcl -tclargs export
#   vitis_hls -f run_hls.tcl -tclargs all      (default)
# Or set HLS_STEP / HLS_MODE environment variable.
# ============================================================================

set script_dir [file dirname [file normalize [info script]]]
set hls_dir    [file normalize [file join $script_dir ".."]]
set block_dir  [file normalize [file join $hls_dir ".."]]

set src_dir    [file join $hls_dir "src"]
set tb_dir     [file join $hls_dir "tb"]
set spec_dir   [file join $block_dir "01_spec"]
set vec_dir    [file join $block_dir "02_golden_model" "test_vectors"]
set dump_dir   [file join $block_dir "04_verification" "sim_dumps"]
set ip_out_dir [file join $block_dir "05_vivado_ip" "ip_repo"]

# Determine run mode from -tclargs, HLS_STEP env var, or HLS_MODE env var (default: all)
# Note: Vitis HLS 2022.2 launcher overwrites env(HLS_MODE) to "tcl", so only accept valid modes.
set valid_modes {csim csynth cosim export all}
set hls_mode "all"
if {[info exists argv] && [llength $argv] > 0} {
    foreach arg $argv {
        set candidate [string tolower $arg]
        if {$candidate in $valid_modes} {
            set hls_mode $candidate
        }
    }
} elseif {[info exists ::env(HLS_STEP)] && [string tolower $::env(HLS_STEP)] in $valid_modes} {
    set hls_mode [string tolower $::env(HLS_STEP)]
} elseif {[info exists ::env(HLS_MODE)] && [string tolower $::env(HLS_MODE)] in $valid_modes} {
    set hls_mode [string tolower $::env(HLS_MODE)]
}

# Use HLS_BUILD_DIR if set; otherwise build in the current working directory
# (e.g., C:\fpga_build\00_evt3_decoder) so Vitis HLS build artifacts stay out of the source repo.
if {[info exists ::env(HLS_BUILD_DIR)] && $::env(HLS_BUILD_DIR) ne ""} {
    set build_dir [file normalize $::env(HLS_BUILD_DIR)]
    file mkdir $build_dir
    cd $build_dir
} else {
    set build_dir [pwd]
}
file mkdir $dump_dir

puts "========================================================================"
puts " Block 00: evt3_decoder — Vitis HLS 2022.2"
puts " HLS_MODE   : $hls_mode"
puts " Build Dir  : $build_dir"
puts " HLS Dir    : $hls_dir"
puts " Spec Dir   : $spec_dir"
puts " Vectors    : $vec_dir"
puts " Sim Dumps  : $dump_dir"
puts "========================================================================"

set proj_name "prj_evt3_decoder"
set sol_name  "sol_ultra96v2"

# Only reset project on 'all' so incremental gates (csim -> csynth -> cosim -> export)
# preserve prior synthesis/build artifacts cleanly.
if {$hls_mode eq "all"} {
    open_project -reset $proj_name
} else {
    open_project $proj_name
}

set_top evt3_decoder

set cflags_src "-I$spec_dir"
set cflags_tb  "-I$spec_dir -I$src_dir"

add_files [file join $src_dir "evt3_decoder.cpp"] -cflags $cflags_src
add_files [file join $src_dir "evt3_decoder.h"]
add_files -tb [file join $tb_dir "tb_evt3_decoder.cpp"] -cflags $cflags_tb

if {$hls_mode eq "all"} {
    open_solution -reset $sol_name -flow_target vivado
} else {
    open_solution $sol_name -flow_target vivado
}

set_part {xczu3eg-sbva484-1-e}
create_clock -period 10.0 -name default

# Execute requested gate(s)
if {$hls_mode eq "csim" || $hls_mode eq "all"} {
    puts ">>> Running C-Simulation (csim_design)..."
    csim_design -clean -argv "$vec_dir $dump_dir"
}

if {$hls_mode eq "csynth" || $hls_mode eq "all"} {
    puts ">>> Running C-Synthesis (csynth_design)..."
    csynth_design
}

if {$hls_mode eq "cosim" || $hls_mode eq "all"} {
    puts ">>> Running RTL Co-Simulation (cosim_design -rtl verilog)..."
    cosim_design -rtl verilog -argv "$vec_dir $dump_dir"
}

if {$hls_mode eq "export" || $hls_mode eq "all"} {
    puts ">>> Exporting Vivado IP Catalog package (export_design)..."
    file mkdir $ip_out_dir
    export_design \
        -rtl verilog \
        -format ip_catalog \
        -output [file join $ip_out_dir "evt3_decoder.zip"] \
        -vendor "p2027_148" \
        -library "hls" \
        -version "1.0" \
        -display_name "evt3_decoder" \
        -description "Block 00: Stateful Continuous-Streaming EVT3 Decoder (16-bit AXI-Stream to 64-bit Event Stream)"
}

puts ">>> Vitis HLS script completed successfully for mode: $hls_mode"
exit

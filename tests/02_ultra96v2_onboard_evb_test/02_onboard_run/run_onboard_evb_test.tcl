# ==============================================================================
# Project p-2027-148 — Live Avnet Ultra96-V2 Physical On-Board Verification
# Executed via Xilinx XSCT 2022.2 over JTAG (AES-ACC-U96-JTAG Rev 2)
# ==============================================================================
set test_root  "C:/p2027_148/tests/02_ultra96v2_onboard_evb_test"
set bit_file   "$test_root/01_bitstream/ultra96v2_evt3_a2s_loopback.bit"
set psu_tcl    "$test_root/01_bitstream/psu_init.tcl"
set elf_file   "$test_root/02_onboard_run/evb_loopback_runner.elf"
set raw_in     "C:/Users/codac/Desktop/Antigravity_FPGA_Project/tests/01_real_raw_pipeline_test/01_input_prep/real_raw_input_words16.bin"
set out_dir    "$test_root/03_outputs"

file mkdir $out_dir

puts "=================================================================="
puts "  p-2027-148: LIVE AVNET ULTRA96-V2 PHYSICAL SILICON EXPERIMENT"
puts "=================================================================="

connect
puts ">>> Connected JTAG targets:"
puts [targets]

# 1. Reset PSU and initialize physical 2 GB LPDDR4
targets -set -filter {name =~ "PSU"}
rst -system
after 1000
puts ">>> Running psu_init (initializing physical Ultra96-V2 LPDDR4)..."
source $psu_tcl
psu_init
after 500

# 2. Program the physical xczu3eg FPGA PL fabric with our Loopback Bitstream!
puts ">>> Programming physical FPGA with $bit_file..."
fpga -file $bit_file
after 500
psu_post_config
after 200
psu_ps_pl_isolation_removal
after 200
psu_ps_pl_reset_config
after 300

# 3. Select Cortex-A53 #0 and release from reset (MMU/caches OFF => direct coherent DDR)
targets -set -filter {name =~ "Cortex-A53 #0"}
rst -processor
after 200

# 4. Load real 60,000-word Sony IMX636 EVT3 binary into physical LPDDR4 @ 0x10000000
puts ">>> Loading 120,000 bytes (60,000 real EVT3 words) into physical LPDDR4 @ 0x10000000..."
dow -data $raw_in 0x10000000
mwr 0x12000000 0x00000000

# 5. Download & execute bare-metal ARM64 benchmark + verification runner
puts ">>> Downloading & running evb_loopback_runner.elf on Cortex-A53 #0 (10 consecutive HW runs)..."
dow $elf_file
con

# 6. Wait 1.5s (10 runs take ~6.3 ms total!), halt Cortex-A53 #0, and check magic signature
after 1500
stop
after 100
set done 0
set magic [lindex [mrd -value 0x12000000 1] 0]
if {$magic == 0x50323037} {
    set done 1
} elseif {$magic == 0xBAD00000} {
    puts "ERROR: On-board runner reported timeout/error!"
} else {
    puts [format "WARNING: Unexpected magic 0x%08X (waiting extra 2s)..." $magic]
    con
    after 2000
    stop
    set magic [lindex [mrd -value 0x12000000 1] 0]
    if {$magic == 0x50323037} { set done 1 }
}

# 7. Read telemetry struct (29 x 32-bit words = 116 bytes) from physical LPDDR4 @ 0x12000000
set tlm [mrd -value 0x12000000 29]
set magic              [lindex $tlm 0]
set num_runs           [lindex $tlm 1]
set s2mm_bytes         [lindex $tlm 2]
set dma_mm2s_sr        [lindex $tlm 3]
set dma_s2mm_sr        [lindex $tlm 4]
set b00_words_consumed [lindex $tlm 5]
set b00_events_emitted [lindex $tlm 6]
set b00_ignored_words  [lindex $tlm 7]
set b00_wrap_count     [lindex $tlm 8]
set b00_status         [lindex $tlm 9]
set b01_events_emitted [lindex $tlm 10]
set b01_bins_emitted   [lindex $tlm 11]
set b01_empty_bins     [lindex $tlm 12]
set b01_total_tokens   [lindex $tlm 13]
set b01_status         [lindex $tlm 14]
set min_cycles         [lindex $tlm 25]
set max_cycles         [lindex $tlm 26]
set sum_cycles         [lindex $tlm 27]
set error_code         [lindex $tlm 28]

puts ""
puts "==================== PHYSICAL SILICON TELEMETRY ===================="
puts [format "  Magic Signature      : 0x%08X (done=%d, err=0x%08X)" $magic $done $error_code]
puts [format "  AXI DMA MM2S_DMASR   : 0x%08X" $dma_mm2s_sr]
puts [format "  AXI DMA S2MM_DMASR   : 0x%08X" $dma_s2mm_sr]
puts [format "  AXI DMA S2MM_LENGTH  : %u bytes (%u x 32-bit tokens)" $s2mm_bytes [expr {$s2mm_bytes / 4}]]
puts "  --- Block 00 (evt3_decoder) ---"
puts [format "  words_consumed_o     : %u" $b00_words_consumed]
puts [format "  events_emitted_o     : %u" $b00_events_emitted]
puts [format "  ignored_words_o      : %u" $b00_ignored_words]
puts [format "  wrap_count_o         : %u" $b00_wrap_count]
puts [format "  status_o             : %u" $b00_status]
puts "  --- Block 01b (async_to_sync_stream) ---"
puts [format "  events_emitted_o     : %u" $b01_events_emitted]
puts [format "  bins_emitted_o       : %u" $b01_bins_emitted]
puts [format "  empty_bins_emitted_o : %u" $b01_empty_bins]
puts [format "  total_tokens_o       : %u" $b01_total_tokens]
puts [format "  status_o             : %u" $b01_status]
puts "  --- Real Hardware Timing (100 MHz AXI Timer, 10 runs) ---"
for {set r 0} {$r < 10} {incr r} {
    set cyc [lindex $tlm [expr {15 + $r}]]
    puts [format "  Run %2d               : %u cycles (%.4f ms)" [expr {$r + 1}] $cyc [expr {$cyc / 100000.0}]]
}
puts [format "  Min Cycles           : %u (%.4f ms)" $min_cycles [expr {$min_cycles / 100000.0}]]
puts [format "  Mean Cycles          : %.1f (%.4f ms)" [expr {$sum_cycles / 10.0}] [expr {$sum_cycles / 1000000.0}]]
puts [format "  Max Cycles           : %u (%.4f ms)" $max_cycles [expr {$max_cycles / 100000.0}]]
puts "===================================================================="

# Save raw telemetry binary + JSON-friendly text
mrd -bin -file "$out_dir/evb_telemetry.bin" 0x12000000 29

# Dump exact physical LPDDR4 output tokens from 0x11000000!
if {$done == 1 && $s2mm_bytes > 0} {
    set num_words [expr {$s2mm_bytes / 4}]
    puts ">>> Dumping $s2mm_bytes bytes ($num_words tokens) from physical LPDDR4 @ 0x11000000 -> evb_ddr_tokens.bin..."
    mrd -bin -file "$out_dir/evb_ddr_tokens.bin" 0x11000000 $num_words
    puts ">>> SUCCESS! Physical LPDDR4 output dumped cleanly."
} else {
    puts "ERROR: Skipping DDR dump because run did not complete cleanly."
}

disconnect
exit

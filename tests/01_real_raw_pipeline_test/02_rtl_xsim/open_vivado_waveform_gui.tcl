# Vivado 2022.2 XSim GUI Startup Tcl Script
# Adds organized signal groups (Input -> Inter-Block -> Output), logs waves, and runs full simulation.

# Create clean waveform groups so Input, Inter-Block, and Output are immediately visible
add_wave_divider "=== CLOCK & INTERRUPTS ==="
add_wave /tb_rtl_pipeline/ap_clk
add_wave /tb_rtl_pipeline/ap_rst_n
add_wave /tb_rtl_pipeline/b00_irq
add_wave /tb_rtl_pipeline/b01_irq

add_wave_divider "=== INPUT -> Block 00 (16-bit Raw EVT3 from Tagged_data) ==="
add_wave /tb_rtl_pipeline/s_words_tvalid
add_wave /tb_rtl_pipeline/s_words_tready
add_wave -radix hex /tb_rtl_pipeline/s_words_tdata
add_wave /tb_rtl_pipeline/s_words_tlast

add_wave_divider "=== INTER-BLOCK: Block 00 -> Block 01b (64-bit Decoded Events) ==="
add_wave /tb_rtl_pipeline/mid_tvalid
add_wave /tb_rtl_pipeline/mid_tready
add_wave -radix hex /tb_rtl_pipeline/mid_tdata
add_wave /tb_rtl_pipeline/mid_tuser
add_wave /tb_rtl_pipeline/mid_tlast
add_wave -radix unsigned /tb_rtl_pipeline/inter_block_beats

add_wave_divider "=== OUTPUT <- Block 01b (24-bit AOC v2 + TUSER 1ms Ticks) ==="
add_wave /tb_rtl_pipeline/m_out_tvalid
add_wave /tb_rtl_pipeline/m_out_tready
add_wave -radix hex /tb_rtl_pipeline/m_out_tdata
add_wave /tb_rtl_pipeline/m_out_tuser
add_wave /tb_rtl_pipeline/m_out_tlast
add_wave -radix unsigned /tb_rtl_pipeline/captured_count

# Log all added waves and run the entire 60,000-word simulation
log_wave /tb_rtl_pipeline/ap_clk
log_wave /tb_rtl_pipeline/ap_rst_n
log_wave /tb_rtl_pipeline/b00_irq
log_wave /tb_rtl_pipeline/b01_irq
log_wave /tb_rtl_pipeline/s_words_*
log_wave /tb_rtl_pipeline/mid_*
log_wave /tb_rtl_pipeline/m_out_*
log_wave /tb_rtl_pipeline/inter_block_beats
log_wave /tb_rtl_pipeline/captured_count

run all

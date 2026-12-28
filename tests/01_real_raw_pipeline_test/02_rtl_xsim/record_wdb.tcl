log_wave -r /tb_rtl_pipeline/ap_clk
log_wave -r /tb_rtl_pipeline/ap_rst_n
log_wave -r /tb_rtl_pipeline/b00_irq
log_wave -r /tb_rtl_pipeline/b01_irq
log_wave -r /tb_rtl_pipeline/s_words_tvalid
log_wave -r /tb_rtl_pipeline/s_words_tready
log_wave -r /tb_rtl_pipeline/s_words_tdata
log_wave -r /tb_rtl_pipeline/s_words_tlast
log_wave -r /tb_rtl_pipeline/mid_tvalid
log_wave -r /tb_rtl_pipeline/mid_tready
log_wave -r /tb_rtl_pipeline/mid_tdata
log_wave -r /tb_rtl_pipeline/mid_tuser
log_wave -r /tb_rtl_pipeline/mid_tlast
log_wave -r /tb_rtl_pipeline/inter_block_beats
log_wave -r /tb_rtl_pipeline/m_out_tvalid
log_wave -r /tb_rtl_pipeline/m_out_tready
log_wave -r /tb_rtl_pipeline/m_out_tdata
log_wave -r /tb_rtl_pipeline/m_out_tuser
log_wave -r /tb_rtl_pipeline/m_out_tlast
log_wave -r /tb_rtl_pipeline/captured_count
run all
quit

# Vivado 2022.2 Block Design & Closed IP Packaging (`hw/vivado_bd/`)

Headless Vivado 2022.2 Tcl scripts for:
- Registering exported HLS IP cores
- Building the integrated Block Design (`MicroBlaze` + `AXI DMA` / `AXI Master` + Block #1 + Block #2 + Interrupt controller)
- Packaging the entire subsystem as a single autonomous closed IP (`Clock`, `Reset`, `AXI-MM`, `IRQ_OUT` only)

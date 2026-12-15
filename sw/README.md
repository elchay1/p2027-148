# Bare-Metal MicroBlaze Firmware (`sw/`)

Autonomous bare-metal firmware for the internal `MicroBlaze` processor:
- Initializes DDR buffers and accelerator AXI-Lite control registers automatically upon reset release (no runtime Python/host control)
- Handles pipeline completion interrupts and asserts external `IRQ_OUT`
- Pending Matan's `app_sources/` reference for alignment with the CEVA/NEMO host interface

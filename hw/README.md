# Hardware IP Blocks (`hw/`)

Clean **AMD Xilinx Vivado / Vitis HLS 2022.2** implementations built block-by-block for `xczu3eg-sbva484-1-e` at **100 MHz (10 ns)**.

Each block follows the strict close-out gate before advancing to the next:
1. Frozen interface spec in `project_docs/specs/`
2. Bit-exact Python Golden Model & test vectors in `golden/`
3. Clean 2022.2 HLS C++ / RTL (`src/`) + self-checking testbench (`tb/`) + headless Tcl (`scripts/`)
4. Automated `vitis_hls` C-Sim, C-Synth, RTL Co-Sim, and IP Export
5. Independent verification report (`0` mismatches vs. Golden Model)

## Subdirectories
- `sanity_demo/` — Minimal AXI4-Stream IP to prove the automated Antigravity ↔ Vitis HLS 2022.2 CLI loop
- `block1_async_to_sync/` — Block #1: AXI4-Master DDR Event Reader + Async-to-Sync converter
- `block2_snn_detector/` — Block #2: 20×11 LIF-Grid Proposer + 49→32→2 Temporal Spiking Rejector
- `vivado_bd/` — Top-level Vivado 2022.2 Block Design Tcl & Autonomous Closed IP packaging

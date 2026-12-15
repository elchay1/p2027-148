---
name: fpga-agent-workflow
description: >-
  AI-Oriented multi-agent workflow for BGU project p-2027-148 using Antigravity
  connected to AMD Xilinx Vivado / Vitis HLS 2022.2 CLI/Tcl tools. Use when
  setting up the toolchain, running a sanity IP demo, or designing, simulating,
  synthesizing, and verifying any pipeline hardware block against the Python
  Golden Model.
---

# FPGA AI-Oriented Multi-Agent Workflow (p-2027-148)

Follow Dr. Erez Manor's engineering mandate (03/12/2026):
- **Pipeline block-by-block:** Close one block completely (spec → HLS/RTL → C-Sim → CSynth → Co-Sim → Golden verification) before starting the next.
- **Rewrite cleanly for 2022.2:** Do not blindly copy Dolev's 2024.2 HLS code. Treat Dolev's Python code as the Golden Model specification.
- **Windows Path Rule:** Always place HLS/Vivado working build directories under an ASCII-only path without spaces (e.g., `C:\p2027_148\work\`).

## 1. Toolchain Discovery (First Step on the Vivado PC)
Verify 2022.2 executables in PowerShell:
```powershell
Get-Command vitis_hls, vivado, xsct -ErrorAction SilentlyContinue
Test-Path "C:\Xilinx\Vitis_HLS\2022.2\bin\vitis_hls.bat"
Test-Path "C:\Xilinx\Vivado\2022.2\bin\vivado.bat"
```
Record the verified paths in `work/toolchain_paths.json` so all subsequent commands invoke them directly.

## 2. Three-Role Agent Separation
Delegate or separate work strictly across three roles:

1. **Coder Agent (`hw-coder`)**
   - Input: Frozen block interface spec + Python Golden Model reference.
   - Output: Clean Vitis HLS 2022.2 C++ (`src/*.cpp`, `src/*.h`) or RTL + self-checking C++ testbench (`tb/*.cpp`) + Tcl driver (`scripts/run_hls.tcl`).
   - Constraint: Target clock `10 ns` (100 MHz), part `xczu3eg-sbva484-1-e`, clean AXI4 / AXI4-Stream / AXI4-Lite pragmas.

2. **Tool Runner Agent (`vivado-runner`)**
   - Executes headless CLI/Tcl commands:
     - `vitis_hls -f scripts/run_hls.tcl` (C-Sim, C-Synth, Export IP, Co-Sim)
     - `vivado -mode batch -source scripts/integrate_bd.tcl` (IP Repo registration, Block Design validation, Synthesis/Utilization/Timing reports)
   - Captures exact logs, latency cycles, LUT/FF/DSP/BRAM numbers, and WNS/WHS timing slack.

3. **Verifier / Reviewer Agent (`hw-verifier`)**
   - Never trusts "PASS" claims without checking raw outputs.
   - Compares hardware simulation output dumps bit-for-bit against the Python Golden Model (`0` mismatches required).
   - Audits edge cases (empty bins / idle gaps, burst saturation, backpressure `TREADY=0`, reset behavior) and writes a concise verification summary for the Google Doc and final report.

## 3. Recommended First Run — Sanity Demo Block
Before implementing Block #1 (Async→Sync DDR Reader), verify the full loop end-to-end on a minimal sanity block (e.g., `sanity_axis_filter`: AXI4-Stream pass-through/counter IP):
1. Python golden script generates 100 test vectors + expected output.
2. `hw-coder` creates `sanity_axis_filter.cpp`, `tb.cpp`, `run_hls.tcl`.
3. `vivado-runner` runs `vitis_hls -f run_hls.tcl` (C-Sim + C-Synth + IP Export) and checks 100 MHz timing + resource report.
4. `hw-verifier` validates bit-exact match and logs the working workflow as proof for Erez.

# Sanity Demo Verification Report — Automated Antigravity ↔ Xilinx 2022.2 Loop

- **Date:** 2026-12-16
- **Block:** `sanity_event_binner` (`hw/sanity_demo/`)
- **Toolchain:** AMD Xilinx **Vitis HLS 2022.2** (SW Build `3670227`) + **Vivado 2022.2** (SW Build `3671981`)
- **Target Device:** `xczu3eg-sbva484-1-e` (Ultra96-V2 / Zynq UltraScale+)
- **Target Clock:** `10.00 ns` (**100 MHz**)
- **Result:** **PASS** (All 4 automated stages passed on first run with **0 mismatches**)

---

## 1. Purpose (Proof of AI-Oriented Engineering Environment)

This sanity block proves the end-to-end automated multi-agent workflow requested by Dr. Erez Manor (Meeting 3, 2026-12-03):
1. **Python Golden Model** (`golden/sanity_demo_golden.py`) generates deterministic test vectors and bit-exact expected outputs.
2. **Coder (`hw-coder`)** generates clean Vitis HLS 2022.2 C++ (`AXI4-Stream` with `TUSER[0]` 1 ms closing tick + `TLAST` + `AXI4-Lite` control), self-checking C++ testbench, and headless Tcl scripts.
3. **Tool Runner (`vivado-runner`)** runs `vitis_hls -f run_hls.tcl` (C-Sim, C-Synth, IP Export) and `vivado -mode batch -source test_bd.tcl` (IP Repo registration, Block Design instantiation, address assignment, and `validate_bd_design`).
4. **Verifier (`hw-verifier`)** independently compares raw hardware simulation output dumps bit-for-bit against the Python Golden Model and audits the synthesis reports.

---

## 2. Verified Functional Coverage (`0` Mismatches)

| Test Case / Edge Condition | Beats | Result |
|---|---:|---|
| Corner & boundary pixels: `(0,0)`, `(63,63)`, `(64,64)`, `(1216,640)`, `(1279,719)` | 20 events | Exact (`cell_id` 0..219 verified) |
| Closing ticks with **nonzero `TDATA`** (ensures ticks are never counted as events) | 15 ticks | Exact (`TUSER[0]=1`, summary tag `0xFF`) |
| Consecutive **empty bins** (bins 1..3 idle gap) | 3 empty bins | Exact (`bin_events=0`, `bin_id` advances) |
| Single-cell burst (40 events in one bin) & mixed-density bins | 67 events | Exact running & total counts |
| AXI-Lite status registers (`events_seen`, `ticks_seen`) | — | Exact (`events_seen=87`, `ticks_seen=15`) |
| **Total Independent Verification** | **102 / 102 beats** | **PASS — 0 mismatches** |

---

## 3. Vitis HLS 2022.2 Synthesis & Timing Summary (`sol_100mhz`)

Source: `work/sanity_demo/hls_proj/sol_100mhz/syn/report/sanity_event_binner_csynth.rpt`

| Metric | Value | Notes |
|---|---|---|
| Target Clock Period | `10.00 ns` (100 MHz) | Uncertainty: `2.70 ns` |
| **Estimated Clock Period** | **`3.128 ns`** | **Estimated Fmax: `319.64 MHz`** (>3× margin) |
| Loop Pipeline (`process_loop`) | **II = 1** (target 1) | Iteration latency: 3 cycles, 1 beat/cycle |
| **LUT** | **660** (~0% of 70,560) | Includes `control_s_axi` (232 LUT) |
| **FF** | **343** (~0% of 141,120) | Includes `control_s_axi` (150 FF) |
| **DSP** | **0** (0% of 360) | Shift-add `gy*20 + gx` |
| **BRAM_18K** | **0** (0% of 432) | Streaming kernel |

---

## 4. Vivado 2022.2 Headless Block Design Validation

- Exported IP VLNV: `bgu.p2027_148:hls:sanity_event_binner:1.0` (`work/sanity_demo/ip/sanity_event_binner.zip`)
- Headless Vivado (`hw/sanity_demo/scripts/test_bd.tcl`):
  - Loaded user IP repository (`impl/ip`)
  - Instantiated `sanity_event_binner_0` in `sanity_bd`
  - Assigned AXI-Lite control segment (`0x0000_0000 [64K]`) and 100 MHz clock metadata
  - `validate_bd_design`: **PASS (0 errors, 0 critical warnings)**

---

## 5. How to Reproduce (Single Command)

```powershell
cd C:\p2027_148
powershell -ExecutionPolicy Bypass -File .\hw\sanity_demo\scripts\run_all.ps1
```
Total runtime: **~1.5 minutes** end-to-end on Vivado/Vitis HLS 2022.2.

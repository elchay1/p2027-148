# Test 02 — Physical Avnet Ultra96-V2 On-Board EVB Loopback Verification

**Project:** `p-2027-148` — Autonomous FPGA Hardware Accelerator for Real-Time Event-Based Object Detection  
**Date:** 29.12.2026  
**Target Hardware:** Avnet Ultra96-V2 (`xczu3eg-sbva484-1-e`, 2 GB LPDDR4, `100 MHz` PL clock, `AES-ACC-U96-JTAG Rev 2`)  
**Status:** **100% 3-WAY BIT-EXACT PASS ON PHYSICAL SILICON** (Fulfills Meeting 4 Dr. Erez Manor Stop-Gate)

---

## Key Verified Physical Silicon Results

| Metric | Python Golden Model | Vivado 2022.2 RTL Sim | Physical Ultra96-V2 Silicon | Status |
|---|---|---|---|---|
| **Output Tokens (32-bit)** | `2,822` | `2,822` | **`2,822`** (`11,288` B via S2MM) | **100% PASS** |
| **Bit-Exact Mismatches** | Reference | `0` | **`0`** | **100% PASS** |
| **Output Binary SHA-256** | `ffaca0b38397cec6...` | `ffaca0b38397cec6...` | **`ffaca0b38397cec6...`** | **IDENTICAL** |
| **Block 00 Telemetry** | `60000 / 2339 / 20544 / 0 / 5` | `60000 / 2339 / 20544 / 0 / 5` | **`60000 / 2339 / 20544 / 0 / 5`** | **100% PASS** |
| **Block 01b Telemetry** | `2339 / 483 / 5 / 2822 / 0` | `2339 / 483 / 5 / 2822 / 0` | **`2339 / 483 / 5 / 2822 / 0`** | **100% PASS** |
| **Latency (`100 MHz`, 10 runs)** | — | `62,358` cyc (`0.6236 ms`) | **`62,587.9` cyc (`0.6259 ms`)** | `±0.31 µs` jitter |
| **Throughput** | — | `96.22 Mwords/s` | **`95.87 Mwords/s` (`191.73 MB/s`)** | **770.3× Real-Time** |
| **FPGA Utilization (Total)** | — | — | **`6,220` LUT (`8.82%`), `4` BRAM (`1.85%`), `0` DSP** | **91.2% LUT Free** |
| **Timing Closure (`100 MHz`)** | — | — | **`WNS = +5.850 ns`, `Fmax = 240.96 MHz`** | **0 Failing** |

---

## Folder Structure

- `01_bitstream/` — Routed Ultra96-V2 `.bit`, `.xsa`, `.hwh` (PYNQ-ready!), `psu_init.tcl`, and Vivado `impl_1` utilization, timing, and power reports.
- `02_onboard_run/` — Bare-metal Cortex-A53 #0 runner (`evb_loopback_runner.c`, `start.S`, `link.ld`, `evb_loopback_runner.elf`) and automated Xilinx XSCT JTAG execution script (`run_onboard_evb_test.tcl`).
- `03_outputs/` — Raw binary dumps directly from physical Ultra96-V2 LPDDR4: `evb_ddr_tokens.bin` (`11,288` bytes) and `evb_telemetry.bin` (`116` bytes).
- `04_analysis/` — Independent 3-way verifier (`verify_onboard_evb.py`), machine-readable summary (`evb_verification_summary.json`), and the 4-page academic Hebrew PDF report (`Ultra96V2_OnBoard_Verification_Report_p2027_148.pdf`).

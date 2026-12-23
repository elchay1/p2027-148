# Block #1 Verification Report — `async_to_sync_ddr_reader`

- **Date:** 2026-12-23
- **Block:** `async_to_sync_ddr_reader` (`hw/block1_async_to_sync/`)
- **Toolchain:** AMD Xilinx **Vitis HLS 2022.2** (SW Build `3670227`) + **Vivado 2022.2** (SW Build `3671981`)
- **Target Device:** `xczu3eg-sbva484-1-e` (Ultra96-V2 / Zynq UltraScale+)
- **Target Clock:** `10.00 ns` (**100 MHz**)
- **Overall Result:** **PASS** — C-Sim, C-Synth, **Verilog RTL Co-Sim**, Independent Python Verification, and Vivado BD Validation all passed with **0 mismatches**.

---

## 1. Interfaces (Aligned with `evt3-fpga-main` & `aoc-fpga-main/v2`)

- **Input (`m_axi_gmem_in`, 64-bit AXI4 Memory-Mapped Master):** reads burst-aligned 64-bit decoded event words from DDR:
  - `bits[10:0]` = `x` (11-bit), `bits[21:11]` = `y` (11-bit, clipped to `0..719`), `bit[22]` = `p` (ignored), `bits[62:23]` = `timestamp_us` (40-bit µs).
- **Output (`m_axis_out`, 32-bit AXI4-Stream + `TUSER[0]` + `TLAST`):**
  - Event beat (`TUSER[0]=0`): `TDATA[10:0]=x`, `TDATA[20:11]=y`, `TDATA[31:21]=0`.
  - Standalone 1 ms closing tick (`TUSER[0]=1`): `TDATA=0`, emitted on every 1 ms boundary including **all empty bins** and final bin (`TLAST=1` on final beat).
- **Control & Telemetry (`s_axi_control`, AXI4-Lite):**
  - `0x00` `AP_CTRL` (`ap_start`, `ap_done`, `ap_idle`, `ap_ready`), `0x04/0x08/0x0c` Interrupts
  - `0x10/0x14` `ddr_events` (64-bit physical base address)
  - `0x1c` `event_count`, `0x24` `bin_period_us` (default `1000`), `0x2c` `min_bins`
  - `0x34` `origin_us_out`, `0x44` `beats_emitted`, `0x54` `bins_closed`, `0x64` `empty_bins_emitted`, `0x74` `status_flags` (`bit0`=non-monotonic clamped, `bit1`=empty input, `bit2`=coord clipped).

---

## 2. Independent Verification Results (C-Sim & Verilog RTL Co-Sim)

| Case | DDR Events | AXIS Beats | Bins Closed | Empty Bins | Flags | C-Sim | Verilog RTL Co-Sim |
|---|---:|---:|---:|---:|---:|---|---|
| `gaps_and_boundaries` | 8 | 20 | 12 | 8 | `0x0` | **PASS** | **PASS** |
| `burst_and_trailing_bins` | 64 | 67 | 3 | 2 | `0x0` | **PASS** | **PASS** |
| `empty_recording` | 0 | 10 | 10 | 10 | `0x2` | **PASS** | **PASS** |
| `non_monotonic_and_clip` | 4 | 8 | 4 | 1 | `0x5` | **PASS** | **PASS** |
| `timestamp_40bit_wrap` | 2 | 7 | 5 | 3 | `0x0` | **PASS** | **PASS** |
| `dense_multibin_stress` | 120 | 135 | 15 | 6 | `0x0` | **PASS** | **PASS** |
| **Total** | **198** | **247** | **49** | **30** | — | **247/247 (0 err)** | **247/247 (0 err)** |

- **Verilog RTL Co-Sim (`xsim`):** **PASS**, total execution **2,584 cycles** across all 6 cases (`min 176 / avg 475 / max 1,271` cycles per call; `25.84 µs` total @ 100 MHz).

---

## 3. Vitis HLS 2022.2 Synthesis & Vivado BD Summary (`sol_100mhz`)

| Metric | Measured Value | Available (`xczu3eg`) | Utilization / Margin |
|---|---:|---:|---|
| Target Clock / Uncertainty | `10.00 ns` / `2.70 ns` | — | 100 MHz target |
| **Estimated Clock Period** | **`7.300 ns`** | — | **Est. Fmax `136.99 MHz`** (meets 100 MHz) |
| **LUT** | **5,070** | 70,560 | **7.18%** (incl. `gmem_in` 2,281 + `control` 680) |
| **FF** | **2,639** | 141,120 | **1.87%** |
| **DSP** | **0** | 360 | **0.00%** (zero-divider edge accumulator) |
| **BRAM_18K** | **0** | 432 | **0.00%** |
| **Vivado 2022.2 BD Validation** | `bgu.p2027_148:hls:async_to_sync_ddr_reader:1.0` | — | **`validate_bd_design` PASS** (0 errors) |

---

## 4. Reproduce in One Command

```powershell
cd C:\p2027_148
powershell -ExecutionPolicy Bypass -File .\hw\block1_async_to_sync\scripts\run_all.ps1
```

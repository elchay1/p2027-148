# Block 00: `evt3_decoder` — Continuous-Streaming EVT3 Hardware Decoder

**Status:** COMPLETE — Verified 100% Bit-Exact in C-Sim & Verilog RTL Co-Sim, Packaged for Vivado 2022.2

## Purpose
Decodes compressed 16-bit **EVT3** event-camera streams (Sony IMX636) into unpacked 64-bit `(x, y, p, timestamp_us)` events over `AXI4-Stream`, matching the exact input word layout of **Block 01 (`01_async_to_sync`)**.

Upgraded from last year's `evt3-fpga-main` prototype (Vivado 2024.2, single-shot PYNQ) for **Project p-2027-148** (Vivado/Vitis HLS 2022.2, autonomous MicroBlaze on Ultra96-V2):
- **Continuous Chunked Streaming:** All 11 decoder context registers persist in `static` hardware registers across DMA chunks (`EVT3_FLAG_RESET_STATE=0`), solving the #1 streaming limitation from last year.
- **Optimized Vector Expansion:** Removed the redundant `UNROLL` loops in `EMIT_VECT12` / `EMIT_VECT8`, achieving `II = 1` with ultra-low area (`1,856 LUT`, `0 BRAM`, `0 DSP`) and **`338.18 MHz`** estimated Fmax.
- **MicroBlaze Control & Telemetry:** Exposes AXI4-Lite `flags` (`RESET_STATE`, `EMIT_END_PKT`), 5 telemetry counters (`words_consumed`, `events_emitted`, `ignored_words`, `wrap_count`, `status`), and `interrupt`.
- **Safe Termination:** Uses explicit `TUSER[0]=1, TLAST=1` end packet (never confuses a valid `(0,0,0,0)` event with end-of-stream).

## Verified Hardware Results (`xczu3eg-sbva484-1-e`, Vitis HLS 2022.2)

| Metric | Result | Target / Budget | Status |
|---|---|---|---|
| **C-Simulation (Independent QA)** | **8/8 cases 100% Bit-Exact** (0 mismatches) | 100% Bit-Exact | **PASS** |
| **Verilog RTL Co-Simulation (Independent QA)** | **8/8 cases 100% Bit-Exact** (0 mismatches) | 100% Bit-Exact | **PASS** |
| **Multi-Chunk Persistence (`05` → `06`)** | **100% Exact** (`RESET_STATE=0` + cross-chunk wrap) | Continuous DMA | **PASS** |
| **24-Bit Rollover (`03_time_high_24bit_wrap`)** | **2/2 wraps exact** (`2^24 us` offset) | Exact 40-bit wrap | **PASS** |
| **Dense Stress (`08_dense_burst_stress`, 3,052 events)** | **6,946 cycles = 69.46 µs @ 100 MHz** (~44 Mevents/s) | ≥ 10 Mevents/s | **PASS** |
| **Estimated Clock / Fmax** | **2.957 ns (338.18 MHz)** | ≥ 100 MHz (10.0 ns) | **PASS** |
| **LUT / FF Utilization (HLS Estimate)** | **1,856 LUT (2.63%) / 1,023 FF (0.72%)** | < 50% total system | **PASS** |
| **BRAM_18K / DSP** | **0 BRAM (0%) / 0 DSP (0%)** | Minimal footprint | **PASS** |
| **Pipeline II** | **`main_fsm` II = 1** | `II = 1` | **PASS** |

## Directory Layout
- `01_spec/` — Frozen specification (`block_spec.md`) and shared header (`interface_contract.h`).
- `02_golden_model/` — Python Golden Model (`golden_evt3_decoder.py`) and 8 binary test cases (`test_vectors/`).
- `03_hls/` — Vitis HLS 2022.2 C++ source (`src/`), self-checking testbench (`tb/`), and Tcl build script (`scripts/run_hls.tcl`).
- `04_verification/` — Independent bit-exact verifier (`verify_bit_exact.py`) and QA reports (`reports/csim_qa_report.md`, `reports/cosim_qa_report.md`).
- `05_vivado_ip/` — Packaged Vivado IP (`ip_repo/evt3_decoder.zip` & `ip_repo/evt3_decoder_v1_0/`) plus reports (`reports/evt3_decoder_csynth.rpt`, `reports/evt3_decoder_cosim.rpt`, `reports/xevt3_decoder_hw.h`).
- `06_microblaze_driver/` — Bare-metal MicroBlaze C driver (`evt3_decoder_driver.h/.c`).

## Integration into Matan's MicroBlaze Block Design (Vivado 2022.2)
1. Add `blocks/00_evt3_decoder/05_vivado_ip/ip_repo` to Vivado IP Repository (`p2027_148:hls:evt3_decoder:1.0`).
2. Connect:
   - `s_axi_control` → `microblaze_0_axi_periph` at **`0xA0010000` (64K)** (alongside `async_to_sync_0` at `0xA0000000`, `axi_timer_0` at `0xA0020000`, `axi_intc` at `0xA0030000`).
   - `s_axis_words` ← `axi_dma_0/M_AXIS_MM2S` (16-bit raw EVT3 words from DDR).
   - `m_axis_events` → bounded `AXI4-Stream Data FIFO` (64-bit, depth ≥ 512) → Block 01 (`async_to_sync`).
   - `ap_clk` (`100 MHz`), `ap_rst_n`, `interrupt` → `microblaze_0_axi_intc`.

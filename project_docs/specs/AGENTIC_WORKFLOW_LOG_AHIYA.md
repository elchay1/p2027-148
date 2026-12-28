# Agentic Engineering Workflow Log — Project p-2027-148

> This log documents the multi-agent AI development and verification workflow built for Project p-2027-148, as requested by Dr. Erez Manor for inclusion in the final engineering report.

## Multi-Agent Team Architecture

| Agent Role | Responsibility | Inputs | Outputs | Verification Gate |
|---|---|---|---|---|
| **Project Manager & Architect** | System partitioning, frozen interface specs, task delegation, quality gate enforcement | Requirements, baseline repos, supervisor notes | `block_spec.md`, `interface_contract.h`, agent briefs | User approval on Spec Freeze |
| **Golden Model Agent** | Reference algorithm in Python + comprehensive edge-case test vectors | `block_spec.md`, baseline `aoc-fpga v2` rules | `golden_*.py`, `test_vectors/` | Sanity & edge-case coverage check |
| **HLS Design Agent** | Vitis HLS 2022.2 C++ RTL implementation, C++ testbench, Tcl automation | `block_spec.md`, `interface_contract.h` | `03_hls/src/`, `03_hls/tb/`, `03_hls/scripts/` | Clean compile, II=1, burst AXI |
| **Verification & QA Agent** | Independent bit-exact comparison of C-Sim and RTL Co-Sim outputs vs Golden Model | Golden vectors, simulation dumps | `04_verification/verify_bit_exact.py`, Pass/Fail reports | **0 mismatches** across all cases |
| **EDA / Vivado-Vitis Agent** | Toolchain execution (C-Sim, C-Synth, RTL Co-Sim, Export IP), timing/resource extraction, MicroBlaze driver | `03_hls/`, Tcl scripts | `05_vivado_ip/`, `06_microblaze_driver/` | WNS ≥ 0 at ≥100 MHz, IP packaged |

## Chronological Log

### 2026-12-15 — Block 1 (`01_async_to_sync`) Complete End-to-End Execution
- **Phase 0 (PM/Architect):** Created ASCII-only English workspace `C:\Users\codac\Desktop\Antigravity_FPGA_Project` (preventing Vivado/Vitis Windows Hebrew/space path failures). Froze `01_spec/block_spec.md` and `01_spec/interface_contract.h` (`evt3-fpga` 64-bit DDR input → `aoc-fpga v2` 24-bit + `TUSER[0]` AXI4-Stream output).
- **Phase 1 (Golden Model Agent — Parallel):** Implemented `golden_async_to_sync.py` (stdlib-only) and generated 9 binary test cases covering nominal multi-bin, AT-02 empty gaps (5ms/20ms/50ms = 75 empty ticks), exact 1000us boundaries, 500-event single-bin burst, zero-event pure empty-tick injection, explicit origin + out-of-order clamping, invalid config, no-final-close `TLAST`, and 2,000 real Sony IMX636 events from `aoc-fpga-main/v2/pynq/data/events_sample.npz`.
- **Phase 2 (HLS Design Agent — Parallel):** Implemented 2-stage `DATAFLOW` HLS core (`read_events_ddr` burst reader → 64-deep FIFO → `process_events` unified `II=1` event/tick emitter), self-checking C++ testbench, and incremental `run_hls.tcl` for Vitis HLS 2022.2.
- **Phase 3 (EDA + Verification Agents):**
  - EDA Agent resolved a Vitis HLS 2022.2 launcher quirk (`vitis_hls.bat` overwriting `env(HLS_MODE)`) and ran `csim` in clean build dir `C:\fpga_build\01_async_to_sync`. Result: **9/9 PASS**.
  - Independent Verification Agent ran `verify_bit_exact.py --stage csim` on raw binary dumps: **9/9 PASS (0 mismatches)** → `csim_qa_report.md`.
- **Phase 4 (Synthesis, RTL Co-Sim & IP Export):**
  - C-Synthesis (`csynth`) passed cleanly: **Estimated Fmax = 136.99 MHz** (`7.300 ns` vs `10.0 ns`), **5,389 LUT (7.64%)**, **3,304 FF (2.34%)**, **4 BRAM_18K (0.93%)**, **0 DSP**, `DATAFLOW` confirmed, all 4 loops **`II = 1`**.
  - **Bug Caught & Fixed during RTL Co-Sim:** Initial `cosim_design` passed XSIM RTL simulation (`9/9`) and cases 1–2 in post-check, then hit `SIGSEGV` in `ENTER_WRAPC_PC` on case 3 because Vitis HLS Co-Sim's `m_axi` wrapper (`depth=4096`) reads 4096 elements from the TB pointer while the TB had only allocated `num_events` (6 elements). Fixed TB allocation to `max(num_events, 4096)` and re-ran `cosim_design -rtl verilog`: **9/9 PASS**, max latency **2,211 cycles** (`22.11 µs` for 2,000 events / 20ms).
  - Independent Verification Agent ran `verify_bit_exact.py --stage cosim`: **9/9 PASS (0 mismatches)** → `cosim_qa_report.md`.
  - `export_design -format ip_catalog` packaged `async_to_sync.zip` and unpacked `ip_repo/async_to_sync_v1_0/` for direct Vivado 2022.2 IP Integrator import.
- **Phase 5 (MicroBlaze Driver & Sign-off):** Extracted exact Vivado-generated AXI-Lite register map (`xasync_to_sync_hw.h`), implemented bare-metal C driver (`06_microblaze_driver/async_to_sync_driver.c/h`), and finalized all documentation.

### 2026-12-16 — Block 00 (`00_evt3_decoder`) Complete End-to-End Adaptation from `evt3-fpga-main`
- **Phase 0 (PM/Architect):** Audited last year's `evt3-fpga-main` (Vivado 2024.2) and froze `blocks/00_evt3_decoder/01_spec/block_spec.md` & `interface_contract.h` targeting Vitis HLS 2022.2 and Matan's MicroBlaze skeleton (`100 MHz`, `s_axi_control` at `0xA0010000`, `interrupt` to `axi_intc`). Addressed all baseline limitations: persistent `static` state across DMA chunks (`EVT3_FLAG_RESET_STATE`), removal of dead `UNROLL` loops in `VECT_12`/`VECT_8`, explicit `TUSER=1, TLAST=1` end signaling (`EVT3_FLAG_EMIT_END_PKT`), and 5 AXI-Lite telemetry counters.
- **Phase 1 (EVT3 Golden Model Agent — Parallel):** Implemented `golden_evt3_decoder.py` (40-bit unsigned wrap) and generated 8 test cases covering `(0,0,0,0)` event safety, dense `VECT_12`/`VECT_8` expansion, 24-bit `EVT_TIME_HIGH` double rollover, ignored words & pre-high events, multi-chunk state persistence (`05` → `06` with `RESET_STATE=0` and cross-chunk wrap), `EMIT_END_PKT=0` seamless streaming, and a 1,000-word dense burst (3,052 events).
- **Phase 2 (EVT3 Vitis HLS Agent — Parallel):** Implemented `evt3_decoder.cpp/.h`, self-checking `tb_evt3_decoder.cpp` (explicit 12-byte unpadded record IO), and `run_hls.tcl` for Vitis HLS 2022.2.
- **Phase 3 & 4 (C-Sim, C-Synth, RTL Co-Sim, Independent QA, IP Export):**
  - C-Sim: **8/8 PASS** on first try; Independent `verify_bit_exact.py --stage csim`: **8/8 PASS (0 mismatches)**.
  - C-Synth (`csynth`): **Estimated Fmax = 338.18 MHz (`2.957 ns`)**, **1,856 LUT (2.63%)**, **1,023 FF (0.72%)**, **0 BRAM**, **0 DSP**, `main_fsm` **`II = 1`**.
  - Verilog RTL Co-Sim (`cosim`): **8/8 PASS** on first try; max latency **6,946 cycles (`69.46 µs`)** for 3,052 decoded events (~44 Mevents/s peak at 100 MHz); Independent `verify_bit_exact.py --stage cosim`: **8/8 PASS (0 mismatches)**.
  - Exported Vivado 2022.2 IP (`evt3_decoder.zip` + unpacked `ip_repo/evt3_decoder_v1_0/`).
- **Phase 5 (MicroBlaze Driver & Docs):** Extracted exact AXI-Lite register map (`xevt3_decoder_hw.h`), implemented `06_microblaze_driver/evt3_decoder_driver.c/h`, and updated project tracker.

# Test 01: Real `Tagged_data` Autonomous 2-Block Hardware Pipeline Verification

This folder contains a self-contained, end-to-end hardware test running real Prophesee / Sony IMX636 EVT 3.0 camera data (`camera0_250120_093243.raw`) and matching drone Ground Truth labels (`camera0_250120_093243.npy`) through our **two-block autonomous FPGA pipeline**:

```
[16-bit Raw EVT3 .bin] ──▶ [Block 00: evt3_decoder] ──(64-bit AXI4-Stream)──▶ [Block 01b: async_to_sync_stream] ──▶ [24-bit AOC v2 + 1ms Ticks]
```

## Folder Structure

| Subfolder | Purpose |
| :--- | :--- |
| `01_input_prep/` | `prepare_real_raw_slice.py` strips the `% ... % end` ASCII header from `Tagged_data` (read-only) and saves `real_raw_input_words16.bin` (60,000 real 16-bit EVT3 words = `482.115 ms` of drone footage) + `input_metadata.json`. |
| `02_hls_pipeline/` | Vitis HLS 2022.2 C-Simulation wrapper (`evt3_a2s_pipeline.cpp/.h`), testbench (`tb_real_raw_pipeline.cpp`), and Tcl script (`run_hls_real_test.tcl`). |
| `02_rtl_xsim/` | **Vivado 2022.2 XSim Verilog RTL Simulation** (`tb_rtl_pipeline.sv` + `run_vivado_xsim.ps1`) connecting the **actual unmodified exported Verilog IPs** (`evt3_decoder.v` → `async_to_sync_stream.v`) via real AXI4-Lite control registers and AXI4-Stream `TVALID/TREADY` handshakes. |
| `03_outputs/` | Raw saved pipeline outputs: `hw_rtl_tokens.bin` & `hw_rtl_telemetry.txt` (Vivado Verilog RTL), `hw_pipeline_tokens.bin` & `hw_pipeline_telemetry.txt` (Vitis HLS C-Sim), and `hw_decoded_bins_summary.csv` (per-1ms-bin breakdown). |
| `04_analysis/` | Independent verification & analysis script (`analyze_real_raw_results.py`) and full report (`analysis_report.md`). |

## Key Verified Results

- **3-Way Bit-Exact Match:** **PASS — 100% IDENTICAL** across all `2,822` output tokens and all `10/10` AXI-Lite telemetry registers (**Vivado Verilog RTL == Vitis HLS C-Sim == Python Golden Model**).
- **Autonomous Hardware Execution:** Block 01b asserted its `ap_done` interrupt just **8 clock cycles (`80 ns`)** after Block 00 — proving full concurrent streaming overlap with zero CPU intervention.
- **Real-Time Speedup (`100 MHz`):** Processed **`482.115 ms`** of real camera footage in **`0.6236 ms`** (`62,358` clock cycles) = **`773.1× faster than real time`**.
- **Drone Target Fidelity:** Events in the hardware output align directly inside the labeled `11×5 px` flying drone bounding boxes at **`228×–775×`** higher spatial density than the background.

## How to Re-Run Everything

```powershell
# 1. Prepare real EVT3 slice from Tagged_data
python 01_input_prep\prepare_real_raw_slice.py

# 2. Run Vivado 2022.2 XSim Verilog RTL simulation of both exported IPs
powershell -ExecutionPolicy Bypass -File 02_rtl_xsim\run_vivado_xsim.ps1

# 3. Run independent 3-way verification & Ground Truth analysis
python 04_analysis\analyze_real_raw_results.py
```

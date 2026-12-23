# Current Status & Action Plan (Updated: 2026-12-23)

## Current Status
- **Done:**
  - Vivado / Vitis / Vitis HLS 2022.2 verified on lab PC under clean ASCII path `C:\p2027_148`.
  - **Step 1 Complete — Python Golden Model Spec & Illustrated PDF:** [GOLDEN_MODEL_AND_BLOCK1_SPEC.md](specs/GOLDEN_MODEL_AND_BLOCK1_SPEC.md) + [01_Golden_Model_Guide.pdf](guides/01_Golden_Model_Guide.pdf).
  - **Step 2 Complete — Sanity Demo Automated Loop & Illustrated PDF:** `hw/sanity_demo/` verified `102/102` bit-exact, `319.64 MHz` est. Fmax, Vivado BD PASS — [SANITY_DEMO_VERIFICATION.md](specs/SANITY_DEMO_VERIFICATION.md) + [02_Sanity_Demo_Guide.pdf](guides/02_Sanity_Demo_Guide.pdf).
  - **Block #1 Complete (`hw/block1_async_to_sync/` — `async_to_sync_ddr_reader`) & Illustrated PDF:**
    - 64-bit `AXI4-Master` (`m_axi_gmem_in`) reading decoded events from DDR → zero-divider Edge Accumulator → `AXI4-Stream` 32-bit + `TUSER[0]=1` 1 ms closing ticks (including empty bins) + `AXI4-Lite` control/telemetry (`0x00..0x78`).
    - Verified bit-exact across **6/6 test cases (247/247 beats, 0 mismatches)** in BOTH **C-Sim** AND **Verilog RTL Co-Sim (`xsim`, 2,584 cycles / 25.84 µs)**!
    - Synthesis (`xczu3eg-sbva484-1-e` @ 100 MHz): **`7.300 ns` (`137 MHz`)**, **5,070 LUT (7.2%)**, **2,639 FF (1.9%)**, **0 DSP**, **0 BRAM**, Vivado 2022.2 BD `validate_bd_design` **PASS**.
    - See [BLOCK1_VERIFICATION.md](specs/BLOCK1_VERIFICATION.md) + [03_Block1_Async_to_Sync_Guide.pdf](guides/03_Block1_Async_to_Sync_Guide.pdf).
- **Blocker Still Open:** `vitis example.zip` from Matan is missing `app_sources/`.

---

## Next Steps (Before & After Postponed Meeting with Erez)
1. **Sync with Matan & Ahiya:**
   - Request `app_sources/` from Matan + confirm Ultra96-V2 vs. `ultra96v1` board part.
   - Have Ahiya pull `C:\p2027_148` and run `hw\block1_async_to_sync\scripts\run_all.ps1` + review Block #1 register map (`0x00..0x78`) for MicroBlaze firmware.
2. **Update Shared Google Doc:**
   - Summarize Golden Model mastery, Sanity Demo proof, and **Block #1 closed through Verilog RTL Co-Sim + Vivado 2022.2 BD**.
   - Confirm with Erez if DDR input from CEVA is decoded 64-bit events (direct into Block #1) or raw 16-bit EVT3 (requiring optional Block #0 EVT3 Decoder upstream of Block #1).
3. **Next Hardware Block — Block #2 (`hw/block2_snn_detector/`):**
   - Clean Vitis HLS 2022.2 rewrite of the 20×11 LIF-Grid Proposer + 220×25 Spike-History Buffer + 49→32→2 Q8.8 Temporal Spiking Rejector, verified bit-exact against `aoc-fpga-main/v2` frozen test vectors!

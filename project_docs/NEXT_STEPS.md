# Current Status & Action Plan (Updated: 2026-12-24 — Post Meeting 4)

## Current Status
- **Done (Simulation & Synthesis):**
  - Vivado / Vitis / Vitis HLS 2022.2 verified on lab PC under clean ASCII path `C:\p2027_148`.
  - **Step 1 Complete — Python Golden Model Spec & Illustrated PDF:** [GOLDEN_MODEL_AND_BLOCK1_SPEC.md](specs/GOLDEN_MODEL_AND_BLOCK1_SPEC.md) + [01_Golden_Model_Guide.pdf](guides/01_Golden_Model_Guide.pdf).
  - **Step 2 Complete — Sanity Demo Automated Loop & Illustrated PDF:** `hw/sanity_demo/` verified `102/102` bit-exact, `319.64 MHz` est. Fmax, Vivado BD PASS — [SANITY_DEMO_VERIFICATION.md](specs/SANITY_DEMO_VERIFICATION.md) + [02_Sanity_Demo_Guide.pdf](guides/02_Sanity_Demo_Guide.pdf).
  - **Block #1 Complete in Simulation/HLS (`hw/block1_async_to_sync/` — `async_to_sync_ddr_reader`) & Illustrated PDF:**
    - Verified bit-exact across **6/6 test cases (247/247 beats, 0 mismatches)** in both **C-Sim** and **Verilog RTL Co-Sim (`xsim`, 2,584 cycles / 25.84 µs)**.
    - Synthesis (`xczu3eg-sbva484-1-e` @ 100 MHz): **`7.300 ns` (`137 MHz`)**, **5,070 LUT (7.2%)**, **2,639 FF (1.9%)**, **0 DSP**, **0 BRAM**, Vivado 2022.2 BD `validate_bd_design` **PASS**.
    - See [BLOCK1_VERIFICATION.md](specs/BLOCK1_VERIFICATION.md) + [03_Block1_Async_to_Sync_Guide.pdf](guides/03_Block1_Async_to_Sync_Guide.pdf).
  - **Meeting 4 Reviewed (`Video Project 3.mp4`, 2026-12-24):** See [MEETINGS_SUMMARY.md](MEETINGS_SUMMARY.md).
- **Hard Stop-Gate from Erez (2026-12-24):**
  - **DO NOT advance to Block #2 (SNN/LIF) yet!**
  - Must first complete **physical on-board verification on Ultra96-V2 (`EVB`)** of the current front-end chain (EVT3 Decoder + Async-to-Sync) using **real Elbit `.raw` event data**, **DMA S2MM loopback to DDR**, a **human-inspectable Jupyter notebook**, and **real Latency & Throughput measurements**.
- **Open Blockers / External Dependencies:**
  - `vitis example.zip` from Matan is still missing `app_sources/`.
  - Need to sync with **Ronel** regarding Elbit's `.raw` binary event recordings and event-video viewer/playback for the Ultra96 demo.

---

## Two-Week Sprint Plan (Target: Next Meeting ~07/01/2027)
1. **Unify the Vivado 2022.2 On-Board Verification Block Design (`hw/vivado_bd/`):**
   - Bring the Vivado Block Design shown to Erez (Matan's MicroBlaze + DMA + Timer + SmartConnect + EVT3 Decoder + FIFO + Async-to-Sync + FIFO + Zynq PS) under `C:\p2027_148` with reproducible Tcl scripts.
   - Connect the output FIFO of the current pipeline to **AXI DMA S2MM** writing processed events **back into DDR** (separate destination buffer offset) so the PS/Jupyter can read and inspect them.
   - Confirm exact Ultra96-V2 board part (`xczu3eg-sbva484-1-e` vs. Matan's `ultra96v1` script) and generate a clean bitstream + `.hwh` for PYNQ/Jupyter.
2. **Physical Ultra96-V2 On-Board Verification + Jupyter Notebook:**
   - Connect PC to Ultra96-V2 via Ethernet and run **Jupyter (PYNQ)** on the Zynq PS.
   - Load a **real Elbit `.raw` binary event recording** (NOT random/uninitialized DDR data) into DDR (supporting chunked/cyclic loading).
   - Trigger the hardware pipeline (EVT3 Decoder + Async-to-Sync), read the DMA output buffer back from DDR, and run a **bit-exact comparison** against the Python Golden Model directly inside a readable **Jupyter Notebook**.
   - Measure and record real hardware **Latency & Throughput** (processing time per frame/window, effective event rate vs. 100 MHz budget, and compare against Avi's requirements).
3. **Top-Level Architecture & Verification Status Tracker in GitHub:**
   - Create a clear top-level diagram/table in GitHub showing every pipeline block, its completion state, and an explicit **"Verification Stamp" ("חותמת וריפיקציה")** listing what C-Sim, Co-Sim, and physical Ultra96 board tests passed.
4. **Coordinate with Ronel & Matan:**
   - Talk to **Ronel** about Elbit's `.raw` recordings and converting/rendering them as video (for the eventual Ultra96 + Jupyter NEMO demonstrator with bounding-box/class overlays).
   - Follow up with **Matan** for `app_sources/` (Vitis MicroBlaze firmware sources).
5. **AI Engineering Report Items (MCP + Metrics):**
   - Explore **MCP (Model Context Protocol)** server integration as a cleaner interface between Antigravity and Xilinx/verification tools.
   - Start logging **agent metrics** (token usage, wall-clock runtime, iteration count) per task for the final report (`דו"ח מסכם`).
6. **Gated Next Step (ONLY After Step 2 Passes on Physical Board):**
   - Begin **Block #2 (`hw/block2_snn_detector/`)** — clean Vitis HLS 2022.2 implementation of the 20×11 LIF-Grid Proposer + 220×25 Spike-History Buffer + 49→32→2 Q8.8 Temporal Spiking Rejector.

# Current Status & Action Plan (Updated: 2026-12-15)

## Current Status
- **Done:** Vivado/Vitis 2022.2 Hello World (MicroBlaze sim), Dolev's repos (`evt3-fpga-main.zip`, `aoc-fpga-main.zip`) and paper collected, Matan's `vivado example.zip` received, Preliminary Report (`pre-2027-148.docx`, 06/12/2026) ready, Google Doc active.
- **Blocker Found:** `vitis example.zip` from Matan has **0 C/C++ source files** (`snn_verify_mb/.project` links to `/home/matan/Desktop/LiteRT/Vitis/app_sources/...`). Need Matan to send `app_sources/`.
- **Upcoming Milestone:** Milestone 1 (Architecture & Interface Freeze) & Bi-Weekly Meeting with Erez (~17/12/2026).

---

## Immediate 4-Step Plan for Next Meeting with Erez

### Step 1 — 100% Algorithmic Mastery of Dolev's Golden Model (Owner: Elchay)
- Extract and inspect `aoc-fpga-main/v2/` (`README.md`, `ARCHITECTURE.md`, `INTERFACES.md`, `hls/src/`, `hls/verification/`) and `reference/upstream_local/rejector_flow.ipynb` alongside `evt3-fpga-main/`.
- Produce a concise algorithmic spec + Block #1 interface table covering:
  - Input event format & timestamp semantics (`evt3-fpga-main/docs/timestamp_semantics.md`)
  - 1 ms temporal binning & Empty-Tick / Closing-Tick behavior
  - 20×11 LIF-Grid Proposer → 7×7×25 `Xr` spike window → 49→32→2 Temporal Spiking Rejector
  - Exact 128-bit Golden Output format & test vectors.

### Step 2 — Prove the Antigravity ↔ Vivado/Vitis 2022.2 Agent Pipeline (Sanity Demo)
- On the PC with Vivado/Vitis 2022.2 installed (using a clean ASCII path like `C:\p2027_148`, NO Hebrew/spaces):
  1. Locate `vivado.bat` and `vitis_hls.bat` (typically `C:\Xilinx\Vivado\2022.2\bin\` and `C:\Xilinx\Vitis_HLS\2022.2\bin\`).
  2. Configure the workspace agent workflow (see `.agents/skills/fpga-agent-workflow/SKILL.md`).
  3. Run an end-to-end **sanity demo block** (e.g., a minimal AXI-Stream counter/filter IP): Coder generates HLS C++ + testbench → Runner executes `vitis_hls -f run_csim.tcl` & `csynth` → Verifier compares output bit-exact against a Python golden script and produces a verification report.

### Step 3 — Sync with Matan & Ahiya
- **Message Matan:** Request `/home/matan/Desktop/LiteRT/Vitis/app_sources/` (missing from `vitis example.zip`) + any remaining environment files.
- **Sync with Ahiya:** Confirm he opened `vivado example.zip` in Vivado 2022.2 and reviewed `microblaze_0`, `axi_dma_0`, `tfliteAccel_0`, and `lif_accel_0`. Align parallel tracks per Table 8.1 of `pre-2027-148.docx`.

### Step 4 — Update the Shared Google Doc Before the Meeting
Add a structured section for the upcoming meeting containing:
1. Progress summary (PDR submitted, Golden Model mapped, Matan's `app_sources` gap identified & requested, Antigravity ↔ Vivado/Vitis 2022.2 sanity loop verified).
2. Proposed Block #1 (Async→Sync) interface diagram/table.
3. Three focused questions to open the meeting with Erez:
   - **DDR format:** Raw 16-bit EVT3 words or pre-decoded `(X, Y, timestamp, P)` structs?
   - **Time synchronization:** `TUSER[0]` 1 ms closing-tick (as in `aoc v2`) or clock-rate zero-event injection?
   - **Hardware vs. Simulation:** Stay in full C-Sim + RTL Co-Sim until Block #1 is closed before deploying to Ultra96-V2? (Also verify `ultra96v1` in Matan's Tcl vs. physical Ultra96-V2 board.)

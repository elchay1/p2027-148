# Current Status & Action Plan (Updated: 2026-12-16)

## Current Status
- **Done:**
  - Vivado / Vitis / Vitis HLS 2022.2 verified on lab PC under clean ASCII path `C:\p2027_148` (`scripts/discover_toolchain.ps1` → `work/toolchain_paths.json`).
  - GitHub repository `elchay1/p2027-148` organized with clean structure (`hw/`, `sw/`, `golden/`, `scripts/`, `project_docs/specs/`) and `.gitignore`/`.gitattributes`.
  - **Step 1 Complete — Python Golden Model Spec:** Full algorithmic analysis of `aoc-fpga-main/v2` (`hw_ref`, 20×11 LIF Proposer, 7×7×25 `Xr`, 49→32→2 Q8.8 Spiking Rejector, 128-bit output format) + `evt3-fpga-main` documented in [GOLDEN_MODEL_AND_BLOCK1_SPEC.md](specs/GOLDEN_MODEL_AND_BLOCK1_SPEC.md).
  - **Step 2 Complete — Automated Agent Pipeline Proven (Sanity Demo):** `sanity_event_binner` ran end-to-end via `hw/sanity_demo/scripts/run_all.ps1` (Python Golden → Vitis HLS 2022.2 C-Sim + C-Synth @ 100 MHz, Est. Fmax `319.64 MHz`, `II=1`, 660 LUT / 343 FF / 0 DSP / 0 BRAM → IP Export → Independent Python Bit-Exact Verifier `102/102` beats `0` mismatches → Vivado 2022.2 Block Design `validate_bd_design` PASS). See [SANITY_DEMO_VERIFICATION.md](specs/SANITY_DEMO_VERIFICATION.md).
- **Blocker Still Open:** `vitis example.zip` from Matan has **0 C/C++ source files** (`snn_verify_mb/.project` links to `/home/matan/Desktop/LiteRT/Vitis/app_sources/...`). Need Matan to send `app_sources/`.
- **Upcoming Milestone:** Bi-Weekly Meeting with Dr. Erez Manor (~17/12/2026) & Milestone 1 (Architecture & Interface Freeze for Block #1).

---

## Remaining Actions Before Meeting with Erez (~17/12/2026)

### 1. Review the Algorithmic Spec (100% Conceptual Mastery — Elchay & Ahiya)
- Read [GOLDEN_MODEL_AND_BLOCK1_SPEC.md](specs/GOLDEN_MODEL_AND_BLOCK1_SPEC.md) carefully so both team members can explain every stage cleanly (Proposer Q_.4 leak/threshold/reset, 12 ms look-ahead buffer, 256/50-bin admission cap, Rejector 49→32→2 Q8.8 subtractive reset, 51-entry Softmax ROM, 128-bit record).

### 2. Sync with Matan & Ahiya
- **Message Matan:** Request `/home/matan/Desktop/LiteRT/Vitis/app_sources/` (missing from `vitis example.zip`) + confirm Ultra96-V2 vs. `ultra96v1` board part in his Vivado Tcl.
- **Sync with Ahiya:** Have him clone `https://github.com/elchay1/p2027-148.git` to `C:\p2027_148` and run `hw\sanity_demo\scripts\run_all.ps1` to verify identical reproducibility on his machine, and review Matan's `vivado example.zip` Block Design.

### 3. Update the Shared Google Doc Before the Meeting
Add a structured section for the Dec 17 meeting containing:
1. **Progress Summary:**
   - Clean GitHub repo + Xilinx 2022.2 CLI/Tcl automation environment operational (`C:\p2027_148`).
   - Full Golden Model specification completed ([GOLDEN_MODEL_AND_BLOCK1_SPEC.md](specs/GOLDEN_MODEL_AND_BLOCK1_SPEC.md)).
   - End-to-end Antigravity ↔ Vitis HLS / Vivado 2022.2 **Sanity Demo** verified (`102/102` bit-exact, `319.64 MHz` est. Fmax, `II=1`, Vivado BD validated).
   - Missing `app_sources/` identified in Matan's Vitis archive and requested.
2. **Three Focused Questions to Lock Block #1 Interface with Erez:**
   - **DDR input format from CEVA/Matan:** Pre-decoded `(x, y, timestamp_us, p)` structs (e.g., 64-bit packed) OR raw 16-bit EVT3 words?
   - **Async→Sync signaling:** `TUSER[0]=1` 1 ms closing-tick beats (matching `aoc v2` and our Sanity Demo) OR clock-rate zero-event injection?
   - **Simulation vs. Physical Board:** Stay in full C-Sim + RTL Co-Sim + Vivado BD validation until Block #1 is closed before deploying to Ultra96-V2?

---

## Next Engineering Step (Right After Interface Freeze)
- **Block #1 (`hw/block1_async_to_sync/`):** Write frozen spec → Python Golden Model → clean Vitis HLS 2022.2 AXI4-Master DDR Reader + Async→Sync IP → C-Sim + C-Synth + RTL Co-Sim + Vivado BD integration (`0` mismatches).

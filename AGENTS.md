---
description: Core context, architectural rules, and workflow guidelines for BGU EE Final Project p-2027-148 (Autonomous SNN Event-Based Object Detector FPGA IP).
---

# Project p-2027-148 — Antigravity Workspace Rules & Context

## 1. Project Identity
- **Title:** Autonomous FPGA Hardware Accelerator Based on Spiking Neural Networks for Real-Time Event-Based Object Detection
- **Institution:** Ben-Gurion University of the Negev (BGU), School of Electrical & Computer Engineering
- **Team:** Elchay Avraham (אלחי אברהם) & Ahiya Davidi (אחיה דוידי)
- **Supervisors:** Dr. Erez Manor (technical mentor, Rafael / SCE / BGU) & Prof. Shlomo Greenberg (formal/report grading)
- **Target System:** NEMO Consortium ("מאגד נמו") demonstrator. Due to the Technion downstream chip delay until August (while NEMO ends in September), **Erez shifted the primary demo target on 24/12/2026 directly to the Avnet Ultra96-V2 (`xczu3eg-sbva484-1-e`)** with a **Jupyter/PYNQ over Ethernet** host wrapper for loading real Elbit `.raw` recordings into DDR and visualizing detections — while keeping the PL accelerator + MicroBlaze core clean and autonomous.
- **Final Deadline:** **June 2027** (Milestone 6: June 10, 2027).

## 2. Hard Architectural & Tooling Constraints (From Erez Manor's Meetings)
1. **Closed Autonomous IP Deliverable ("קופסה סגורה") + Ultra96 Demo Wrapper:**
   - Hardware core must boot/run autonomously via **MicroBlaze + ELF firmware** + HLS/RTL accelerators with **external interfaces ONLY:** `Clock`, `Reset`, `AXI Memory-Mapped` (reading/writing DDR), and `IRQ_OUT`.
   - For the NEMO Ultra96 demonstrator (24/12/2026 update), Zynq PS runs **Jupyter (PYNQ) over Ethernet** solely as the external host simulator: feeding chunked Elbit `.raw` event data into DDR, reading results back from DDR, running verification, and rendering interactive event-video + bounding-box/class overlays.
2. **Toolchain Authority — Stick to Matan's Environment:**
   - Use **AMD Xilinx Vivado / Vitis / Vitis HLS 2022.2** (Matan's version), NOT 2024.2 (Dolev's repos were built in 2024.2 and must be adapted/rewritten for 2022.2).
   - **Windows Path Warning:** Never run Vivado/Vitis/HLS inside a path containing Hebrew characters or spaces. Keep build/project workspaces under a clean ASCII path (e.g., `C:\p2027_148`).
3. **Clock & Power Target:**
   - **~100 MHz** system clock (confirmed by Erez on 03/12/2026), ~2.5 W target power.
4. **Block-by-Block Pipeline Methodology & On-Board Verification Gate (CRITICAL — 24/12/2026):**
   - Hardware is a pipeline: design, simulate, and verify **one block completely from start to finish** before moving to the next.
   - **Hard Stop-Gate (24/12/2026):** *"עד שאתם לא מסיימים וריפיקציה, אתם לא ממשיכים לבלוק הבא."* Do **NOT** advance to Block #2 (SNN/LIF) until the current front-end chain (EVT3 Decoder + Block #1 Async-to-Sync) is verified **on the physical Ultra96-V2 board (`EVB`)** using **real Elbit `.raw` data**, **DMA S2MM loopback back to DDR**, a **human-inspectable Jupyter notebook** comparing output bit-exact against the Golden Model, and measured **real Latency & Throughput**.
   - **Block #1:** Async-to-Sync DDR Reader (`hw/block1_async_to_sync`, verified through C-Sim + Verilog RTL Co-Sim + Vivado 2022.2 BD).
   - **Algorithmic Target:** Few-Spike Detector (20×11 LIF-Grid Proposer → 49→32→2 Temporal Spiking Rejector) producing timestamped tracking-vector metadata (128-bit records), **bit-exact** to Dolev's Python Golden Model. Downstream classification/tracking is out of scope.
5. **AI-Oriented Engineering Directive (03/12/2026 & 24/12/2026 — CRITICAL):**
   - **100% conceptual understanding by students**, **AI-agent-driven implementation** (Erez's "99% agent environment / 1% student verification" rule).
   - **Do NOT blindly copy-paste Dolev's HLS code** (*"מבחינתי תכתבו מחדש, אל תיקחו מדולב"*). Use Dolev's Python code & paper as the **Golden Model / specification** and build clean 2022.2 blocks via automated agents.
   - Build a genuine **Antigravity ↔ Vivado / Vitis / Vitis HLS CLI/Tcl** automation loop (and explore **MCP — Model Context Protocol** servers as recommended on 24/12/2026).
   - Document the agent environment thoroughly AND track **agent metrics (token usage, runtime, iteration efficiency)** — explicit deliverables for the final report (`דו"ח מסכם`).
   - Maintain a visible **top-level pipeline block diagram & "Verification Stamp" tracker** in GitHub for Erez.

## 3. Verified File Inventory & Key Findings (Already Audited)
- `pre-2027-148.docx` — Preliminary report (dated 06/12/2026). Includes Gantt & division of labor (Table 8.1):
  - **Elchay:** Baseline EVT3 & Python Golden Model, Fixed-Point SNN HLS Core, PL Pipeline Integration, RTL Co-Sim, Timing Closure, On-board KPI Benchmarking.
  - **Ahiya:** Vivado/Vitis 2022.2 Bring-up, EVT3 Decoder + 1 ms Binning + Empty-Tick, Module C-Sim, AXI DMA / AXI-Lite Register Map, Bare-Metal MicroBlaze Firmware & IRQ Driver, On-board Bitstream Bring-up.
- `Event_Camera_Aerial_Object.pdf` — Reference paper by Avi Hazan & Dolev (event-camera aerial object detection).
- `evt3-fpga-main.zip` — Dolev's 2024.2 EVT3 decoder HLS (`16-bit AXI-Stream` → `64-bit AXI-Stream` packed `x[10:0], y[21:11], p[22], timestamp[62:23]` in µs + `TUSER=1,TLAST=1` end marker).
- `aoc-fpga-main.zip` — Contains both legacy float baseline AND **`v2/`** (2024.2 integer/Q8.8 fixed-point detector with 6-bit persistent weights, ~10.9k LUT / 7 DSP / 14.5 BRAM36; takes decoded `x, y` + `TUSER[0]=1` bin-closing tick; outputs 128-bit detection records).
- `vivado example.zip` — Matan's Vivado **2022.2** reference (`build_vivado.tcl`, `bd/design_1/design_1.bd`, `proj_ips/`, `tflmAccel.xsa`) with `microblaze_0`, `axi_dma_0`, `tfliteAccel_0`, `lif_accel_0`, `timer_hier`. Note: `build_vivado.tcl` specifies `ultra96v1` (`xczu3eg-sbva484-1-i`) — verify board part vs. physical Ultra96-V2.
- `vitis example.zip` — **WARNING (MISSING SOURCES):** `snn_verify_mb/.project` contains broken Eclipse `linkedResources` pointing to `/home/matan/Desktop/LiteRT/Vitis/app_sources/...`. No `.c`/`.cc`/`.h` files are present inside the zip (only `.o` objects and `lscript.ld`). Must request `app_sources/` from Matan.

## 4. Open Technical Items & External Follow-ups (Updated 24/12/2026)
1. **Vivado BD Unification & DMA Loopback:** Unify the Vivado 2022.2 BD (EVT3 Decoder + FIFO + Async-to-Sync + FIFO + DMA S2MM loopback to DDR + MicroBlaze + Zynq PS) inside `C:\p2027_148`, verify Ultra96-V2 board part, and run full on-board EVB verification with real Elbit `.raw` data + Jupyter notebook + Latency/Throughput measurement before starting Block #2.
2. **Ronel (Elbit `.raw` data & viewer):** Sync with Ronel on Elbit's `.raw` binary recordings and converting/rendering them as event video for the Ultra96 + Jupyter NEMO demo.
3. **Matan (`app_sources/`):** Obtain missing Vitis MicroBlaze firmware sources (`app_sources/`) referenced by `vitis example.zip`.
4. **Resolved via Dolev's Repos & Meeting 4:**
   - Pipeline input from Elbit recordings is raw 16-bit EVT3 → EVT3 Decoder (64-bit decoded events) → Block #1 Async-to-Sync (`TUSER[0]=1` 1 ms bin-closing ticks, matching `aoc-fpga-main/v2`).
   - Physical Ultra96-V2 board verification is **mandatory right now** (hard stop-gate before Block #2).

## 5. Detailed Reference Docs in This Repo
- Read `project_docs/MEETINGS_SUMMARY.md` for full faithful summaries and quotes from all 4 recorded meetings with Erez (do NOT re-transcribe the `.mp4` videos unless specifically asked).
- Read `project_docs/NEXT_STEPS.md` for the current action plan, stop-gate checklist, and two-week sprint steps.
- **Pre-Meeting Token & Agent Metrics Rule:** Before every supervisor meeting with Dr. Erez, run `python scripts/agent_metrics_tracker.py` (zero AI token cost) to refresh `project_docs/agent_metrics_report.md` and `project_docs/agent_metrics_summary.json` with exact cumulative token usage, active hours, subagent counts, and MCP status.
- Communicate with the user in concise, practical Hebrew unless asked otherwise.

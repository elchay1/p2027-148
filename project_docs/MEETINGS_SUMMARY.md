# Meeting Recordings Summary — Dr. Erez Manor (p-2027-148)

> Extracted directly from the four recorded meetings in the workspace. Do not re-process the `.mp4` files unless verifying a specific timestamp.

---

## Meeting 1 — Kickoff & PDR Scoping (`Video Project 1.mp4`, ~14 min)
- **Context:** Project kickoff at start of semester; PDR preparation; handover of board from Rotem (last year's team).
- **Key Technical Points:**
  - Builds on last year's SCTN HLS work and Avi & Dolev's event-camera drone-detection paper.
  - Project feeds into the lab's **NEMO Consortium ("מאגד נמו") demonstrator at CEVA** (target ~7–8 months; possible intermediate "interface box" for placement).
  - Pipeline: DDR input (or sparse stream) → Async-to-Sync conversion → Pre-processing → SNN → write results back to DDR + "done" signal to external PC. Downstream ANN is out of scope.
  - **Autonomous execution:** Remove Python/Nengo configuration so that upon power-up it starts running automatically.
  - Dolev's existing assets are disconnected prototypes, not an integrated/closed system.
- **Methodology & Grading:**
  - **Shlomo Greenberg** checks formal/admin completeness (references, headings, Gantt); **do not send drafts to Shlomo**.
  - **Erez Manor** focuses on technical depth; no draft ping-pong.
  - Bi-weekly recurring check-ins + WhatsApp technical support with Erez and Dolev.

---

## Meeting 2 — Architecture Freeze & Environment Alignment (`_פגישת עדכון פרוייקט - 2026_11_19`, ~21 min)
- **Context:** Post-kickoff check-in after initial call with Matan; setting up bi-weekly rhythm and shared Google Doc.
- **Key Technical Points:**
  - **Reference Baseline:** Must be **bit-exact** (or as close as possible) to Dolev's Python Golden Model script (fixed-point version).
  - **Closed IP Deliverable (Deadline: ~June 2027):** Self-contained IP containing **MicroBlaze + ELF** + SNN accelerator + any needed helper blocks, ready to drop into the consortium chip.
  - **External Interface:** ONLY clock, reset, **AXI Memory-Mapped** to/from DDR, and **interrupt out**. Power-up → reset release → starts running autonomously.
  - **Output:** Metadata of tracking vectors for object tracking (not full object classification).
  - **Environment Authority:** **Stick to Matan's tool version/environment** (*"בעיקרון אתם יותר נדבקים לצד של מתן מבחינת הסביבה"*), because Matan integrates the final IP. Adapt Dolev's blocks as needed.
- **Methodology & Timeline:**
  - Maintain a shared **Google Doc** linked in the calendar invite; Erez opens it live every meeting.
  - Weeks 1–2: Vivado/Vitis Hello World on MicroBlaze + inspect Matan's & Dolev's environments.
  - Weeks 3–4: Deep-dive into Dolev's Python Golden Model.
  - End of Month 1: Learning phase complete → active implementation begins.
  - Erez emphasized managing modern AI tools "one level higher" for faster progress than prior years.

---

## Meeting 3 — AI-Agent Methodology & Block #1 Definition (`Video Project 2.mp4`, 2026-12-03, ~28 min)
- **Pre-meeting Student Chat (Part 1, 00:00–14:02):**
  - Both completed MicroBlaze Hello World + `.elf` in simulation (intentionally did not touch the physical board yet).
  - Matan had just sent initial files that day (more pending).
- **Meeting with Erez (Part 2, 14:02–28:01):**
  - **Algorithm Scope:** Target block in the paper/Python Golden Model is the **Few-Spike Detector / Rejector** (not the Classifier).
  - **First Priority:** Before writing hardware code, **spend the coming week mastering the algorithm & Golden Model** (*"שבוע קרוב אתם צריכים להבין מה אתם רוצים לעשות — את האלגוריתמיקה"*).
  - **Block-by-Block Pipeline Rule:** Close Block #1 end-to-end before moving to Block #2.
  - **Block #1 (Async-to-Sync Converter):**
    - Hardware IP block (RTL or Vitis HLS) integrated into Vivado Block Design.
    - **AXI Master** reading raw event structs (`X`, `Y`, `timestamp`, `P`) from DDR → compares `timestamp` against an internal counter → outputs zero/fake events while waiting, real event when timestamp matches → **AXI-Stream** out.
  - **Clock & Power:** Confirmed **~100 MHz** is reasonable/sufficient (~2.5 W target).
  - **Mandatory AI-Agent Workflow (Antigravity + Gemini Pro):**
    - *"העבודה שלכם צריכה להיות 100% הבנה... אבל העבודה הטכנית שלכם הכל AI oriented."*
    - *"מבחינתי תכתבו מחדש, כן? אל תיקחו מדולב."*
    - Build autonomous multi-agent workflow connected directly to **Vivado / Vitis / Vitis HLS** (opens Vivado/Vitis, adds IP to block design, writes RTL/HLS, runs tests, verifies against Golden Model automatically, iterates).
    - **Start with a simple sanity/demo block** so the agent learns the toolchain first.
    - **99% / 1% rule:** 99% effort on building/running the agent environment, 1% manual verification by students.
    - **Final Report:** Must document the entire agent architecture and workflow—not just "the block works".
    - **Reviewer Agent:** Never blindly copy-paste AI output (*"אוסף של קשקושים"*); always use a dedicated **Reviewer Agent** to audit reports and code.
  - **Next Meeting:** Scheduled in 2 weeks (~17/12/2026).

---

## Meeting 4 — Physical Ultra96 Verification Gate, NEMO Demo Shift & MCP (`Video Project 3.mp4`, 2026-12-24, ~25 min)
- **Context:** Postponed bi-weekly check-in; students presented a Vivado 2022.2 Block Design built via Antigravity containing Matan's MicroBlaze + DMA + Timer + SmartConnect + EVT3 Decoder + FIFO + Async-to-Sync + FIFO + Zynq PS.
- **1. MAJOR NEMO Consortium Platform Shift → Ultra96-V2 Demonstrator with Jupyter/PYNQ Wrapper:**
  - The Technion downstream ANN chip is delayed until **August**, while the NEMO consortium ends in **September**.
  - Erez proposed running the final consortium demonstrator **directly on the students' Avnet Ultra96-V2 board**:
    - Connect PC to Ultra96 via **Ethernet** and run **Jupyter (PYNQ)** on the Zynq PS (ARM).
    - Jupyter loads real **Elbit binary event recordings (`.raw`, via Ronel)** into **DDR** (supports cyclic/chunked streaming: *"שלח לי עוד מגה, שלח לי עוד מגה"*).
    - The autonomous PL hardware (MicroBlaze + accelerators) processes the DDR data and writes detection results back to DDR.
    - Jupyter reads results back and presents an **interactive demo UI**: select recording → play → render event video with bounding-box/tracking overlays and class labels (fixed-wing / quadcopter / noise), synchronized to hardware latency.
  - **Action Item:** Contact **Ronel** regarding viewing/converting Elbit's `.raw` binary recordings into playable event video.
- **2. HARD STOP-GATE — Physical On-Board Verification Before Block #2 (SNN/LIF):**
  - Erez praised the agent-driven Vivado BD automation, but set a strict stop-gate (repeated twice):
    - ***"עד שאתם לא מסיימים וריפיקציה, אתם לא ממשיכים לבלוק הבא."***
    - Do **NOT** move on to the SNN/LIF accelerator block until the current front-end chain (EVT3 Decoder + Async-to-Sync) is verified end-to-end **on the physical Ultra96-V2 (`EVB`)**.
  - **Required On-Board Verification Flow:**
    1. Connect the output FIFO of the current pipeline to an **AXI DMA S2MM** channel that writes processed outputs **back into DDR** (at a separate buffer offset).
    2. Load a **real Elbit `.raw` binary recording** into DDR from PS/Jupyter (explicitly **NOT** random/uninitialized DDR memory).
    3. Run the chain on the **physical Ultra96-V2 board**.
    4. Provide a **human-inspectable Jupyter Notebook** (in addition to agent terminal runs) that loads the input, triggers the hardware, reads back DDR output, compares **bit-exact** against the expected Golden output, and **measures real hardware Latency & Throughput** (processing time per frame/window & effective event rate; Erez estimated ~1M sync events @ 100 MHz ≈ 10 ms/frame — check against Avi's requirements).
- **3. Architecture & Verification Tracker in GitHub:**
  - Maintain a clear top-level **block diagram / status map** in GitHub showing all pipeline blocks, which ones are done vs. pending, and a **"Verification Stamp" ("חותמת וריפיקציה")** specifying which tests (C-Sim, Co-Sim, physical Ultra96 board) each block passed.
- **4. AI Engineering Directives (New Requirements for Final Report):**
  - **MCP (Model Context Protocol):** Erez specifically recommended exploring **MCP servers** as the emerging standard for linking AI agents directly to EDA/engineering tools (beyond raw CLI scripts).
  - **Agent Metrics:** Track and document **token consumption, runtime, and agent workflow efficiency** — not only whether the hardware works.
  - **Agent Architecture:** Erez agreed a single orchestrator agent managing specialized roles works well, provided students retain 100% conceptual understanding and clear documentation.
- **Next Meeting:** In 2 weeks (~07/01/2027).

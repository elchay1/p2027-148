# p-2027-148 — Autonomous FPGA SNN Accelerator for Real-Time Event-Based Object Detection

**Ben-Gurion University of the Negev (BGU)** — School of Electrical & Computer Engineering (Final Project `p-2027-148`)

- **Team:** Elchay Avraham & Ahiya Davidi
- **Supervisors:** Dr. Erez Manor (Technical Mentor) & Prof. Shlomo Greenberg
- **Target Platform:** Avnet Ultra96-V2 (`xczu3eg-sbva484-1-e`, Zynq UltraScale+) for the NEMO Consortium demonstrator at CEVA
- **Toolchain:** AMD Xilinx **Vivado / Vitis / Vitis HLS 2022.2**
- **Target Specs:** ~100 MHz system clock, ~2.5 W power envelope, closed autonomous IP ("קופסה סגורה") with zero runtime Python/host intervention

---

## System Architecture

The deliverable is a **self-contained autonomous IP block** that starts running automatically on power-up / reset release:

- **External Interfaces ONLY:** `Clock`, `Reset`, `AXI Memory-Mapped` (DDR read/write), and `IRQ_OUT` (completion interrupt).
- **Internal Architecture:** Bare-metal `MicroBlaze` + `.elf` firmware orchestrating custom Vitis HLS 2022.2 hardware pipeline blocks:

```text
DDR (Events)
   │  AXI4-MM
   ▼
[Block #1: Async-to-Sync DDR Reader]  ──►  AXI4-Stream (time-synced events / 1 ms closing ticks)
   │
   ▼
[Block #2: Few-Spike SNN Detector]    ──►  20×11 LIF-Grid Proposer → 49→32→2 Temporal Spiking Rejector
   │
   ▼
DDR (128-bit Tracking Metadata) + IRQ_OUT
```

All hardware blocks are rewritten cleanly for **2022.2** and verified **bit-exact** against the Python Golden Model using an AI-oriented multi-agent workflow (Coder → Vivado/HLS Runner → Independent Verifier).

---

## Repository Structure

```text
p2027-148/
├── AGENTS.md                         # Core project rules, constraints, and AI workspace context
├── README.md                         # This file
├── .agents/
│   └── skills/
│       └── fpga-agent-workflow/      # Multi-agent Vivado/Vitis HLS 2022.2 automation skill
├── project_docs/
│   ├── MEETINGS_SUMMARY.md           # Faithful summaries of recorded meetings with Dr. Erez Manor
│   ├── NEXT_STEPS.md                 # Current status, blockers, and immediate action plan
│   └── specs/                        # Frozen block interface specs & verification reports
├── golden/                           # Python Golden Model scripts & shared bit-exact test vectors
├── hw/
│   ├── sanity_demo/                  # Minimal AXI-Stream IP proving the automated HLS 2022.2 loop
│   ├── block1_async_to_sync/         # Block #1: AXI4-Master DDR reader + Async-to-Sync converter
│   ├── block2_snn_detector/          # Block #2: 20×11 LIF Proposer + 49→32→2 Spiking Rejector
│   └── vivado_bd/                    # Vivado 2022.2 Block Design Tcl & closed IP packaging scripts
├── sw/                               # Bare-metal MicroBlaze firmware, drivers, and linker scripts
├── scripts/                          # Toolchain discovery & headless Vivado/HLS runner scripts
├── reference/                        # [gitignored] Local extracted reference repos/docs (Dolev/Matan)
└── work/                             # [gitignored] Local Vivado/HLS build outputs & toolchain_paths.json
```

---

## Quick Start (Windows — Vivado 2022.2 PC)

> **Path Rule:** Always clone and build under a short ASCII-only local path **outside OneDrive**, with **no spaces or Hebrew characters** (e.g., `C:\p2027_148`).

1. **Clone the repository:**
   ```powershell
   git clone https://github.com/elchay1/p2027-148.git C:\p2027_148
   cd C:\p2027_148
   ```

2. **Discover and verify the Xilinx 2022.2 toolchain:**
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\scripts\discover_toolchain.ps1
   ```
   This verifies `vivado.bat`, `vitis_hls.bat`, `vitis.bat`, `xsct.bat`, `git`, and `python` and writes your machine-local `work\toolchain_paths.json`.

3. **Keep heavy files out of Git:**
   - Meeting recordings (`.mp4`), reference archives (`.zip`), and large Office/PDF binaries are ignored via `.gitignore`.
   - Store local extracted copies of reference material under `reference/` (gitignored).

---

## Key Project Docs

- [AGENTS.md](AGENTS.md) — Architectural constraints, toolchain authority, and verified file inventory
- [project_docs/NEXT_STEPS.md](project_docs/NEXT_STEPS.md) — Current status & immediate 4-step plan
- [project_docs/MEETINGS_SUMMARY.md](project_docs/MEETINGS_SUMMARY.md) — Summaries of supervisor meetings
- [.agents/skills/fpga-agent-workflow/SKILL.md](.agents/skills/fpga-agent-workflow/SKILL.md) — Multi-agent hardware design & verification loop

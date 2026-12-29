# Project p-2027-148 — Agent Development Metrics, Token Usage & MCP Audit

**Generated:** `2026-12-29T13:52:44` (Local zero-token script: `scripts/agent_metrics_tracker.py`)  
**Primary Conversation:** `f35d41c7-972c-4be1-8c0d-3e723c513a56` (+ `7` specialized subagents)

---

## 1. Executive Summary (Exact Measured Totals from Transcripts)

| Metric | Value | Notes |
|---|---|---|
| **Active Development Time (Wall-Clock)** | **8.3 hours** (`498.3 min`) | Session-aware (gaps > 20 min excluded) |
| **User Prompts (Ahiya)** | `94` | Across HLS, RTL Sim, Docs, Git & Physical EVB |
| **Total Agent Reasoning Turns** | `418` | Main orchestrator + `7` subagents |
| **Total Autonomous Tool Calls** | `621` | Shell, File I/O, Subagents, GitHub, Google Docs |
| **Total Input Tokens (Incl. Cache)** | **`95.18M`** (`95,179,115`) | Exact API usage from transcript logs |
| **Prompt Cache Hits (`cache_read`)** | **`86.67M`** (**`91.1%`** hit rate) | Massive cost & latency savings via context caching |
| **Uncached New Input Tokens** | **`8.51M`** (`8,507,253`) | Net new tokens processed |
| **Total Output Tokens Generated** | **`605.1K`** (`605,144`) | C++ HLS, Verilog, Tcl, Python, C, PDFs, Docs |

---

## 2. Daily Development Timeline (Main Orchestrator)

| Date | Active Time | User Prompts | Agent Turns | Tool Calls | Input Tokens | Cache Hit | Output Tokens |
|---|---:|---:|---:|---:|---:|---:|---:|
| `2026-12-15` | 127.5 min | 25 | 84 | 140 | 15.48M | 92.6% | 109.6K |
| `2026-12-16` | 84.4 min | 14 | 60 | 96 | 23.88M | 95.1% | 104.2K |
| `2026-12-18` | 0.0 min | 0 | 1 | 0 | 499.2K | 0.0% | 77 |
| `2026-12-23` | 25.8 min | 7 | 39 | 81 | 4.84M | 82.6% | 82.9K |
| `2026-12-24` | 44.5 min | 11 | 31 | 37 | 7.44M | 89.2% | 49.2K |
| `2026-12-27` | 8.4 min | 2 | 16 | 32 | 5.81M | 83.2% | 10.6K |
| `2026-12-28` | 64.1 min | 16 | 34 | 42 | 15.37M | 91.0% | 31.4K |
| `2026-12-29` | 143.6 min | 19 | 85 | 112 | 20.24M | 93.4% | 109.5K |

---

## 3. Specialized Subagents Breakdown

| # | Subagent ID | Active Time | Turns | Tool Calls | Input Tokens | Output Tokens |
|---:|---|---:|---:|---:|---:|---:|
| 1 | `a1d61885...` | 2.2 min | 10 | 10 | 57.3K | 17.9K |
| 2 | `87c6e6a9...` | 3.2 min | 11 | 13 | 60.3K | 28.0K |
| 3 | `0fe90fec...` | 5.5 min | 17 | 16 | 93.8K | 9.6K |
| 4 | `0ded3ab9...` | 2.3 min | 12 | 15 | 48.4K | 12.5K |
| 5 | `7f11e31d...` | 2.3 min | 7 | 7 | 36.6K | 19.3K |
| 6 | `0d0abcfc...` | 2.4 min | 10 | 17 | 48.2K | 20.0K |
| 7 | `4fc4e54a...` | 0.1 min | 1 | 3 | 5.8K | 327 |

---

## 4. Tool Usage Distribution (All Agents)

| Tool | Calls |
|---|---:|
| `run_command` | 186 |
| `read_file` | 134 |
| `update_focus` | 95 |
| `write_file` | 88 |
| `update_steps` | 55 |
| `edit_file` | 27 |
| `send_message` | 11 |
| `manage_task` | 9 |
| `invoke_subagent` | 7 |
| `list_plugin_accounts` | 4 |
| `define_subagent` | 4 |
| `search_web` | 1 |

---

## 5. Configured MCP Servers & Tool Integrations

- **`vivado-vitis`** (17 tools): `job_cancel`, `job_list`, `job_log`, `job_status`, `vitis_build`, `vitis_create_app`, `vitis_hls_run`, `vitis_run_xsct`, `vitis_workspace_info`, `vitis_xsdb`, `vivado_build`, `vivado_project_info`, `vivado_read_reports`, `vivado_run_tcl`, `vivado_simulate`, `vivado_xsim_standalone`, `xilinx_info`

### Practical Engineering Takeaway (MCP vs. Direct CLI)
- **MCP Servers (`vivado-vitis`)** provide structured JSON schemas and managed async job tracking (`job_list`, `job_status`, `vivado_build`, `vivado_read_reports`, `vitis_hls_run`) — ideal for standardized synthesis, simulation, and report parsing.
- **Direct CLI / Tcl (`vivado.bat`, `xsct.bat`, `aarch64-none-elf-gcc`)** remained essential for custom low-level hardware bring-up (e.g., Avnet Ultra96-V2 JTAG `psu_init` + `psu_ps_pl_isolation_removal` + bare-metal LPDDR4 DMA verification).
- **Hybrid Workflow Recommendation:** Use MCP/Plugin CLIs (`vivado-vitis`, `github`, `gdocs`) for structured workflows and Git/Docs automation, combined with deterministic Tcl/Python scripts for low-level board bring-up and bit-exact verification.

---
*Re-run anytime with zero AI token cost:* `python C:\p2027_148\scripts\agent_metrics_tracker.py`

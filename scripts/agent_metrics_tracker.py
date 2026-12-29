"""
Project p-2027-148 — Zero-Cost Local Agent & MCP Metrics Tracker
Reads Antigravity conversation transcripts (transcript.jsonl) + all spawned subagents
and extracts EXACT measured token consumption (input, cache_read, output), active
development time (session-aware), tool-call breakdown, model usage, and configured
MCP servers — completely locally with ZERO AI token cost!

Usage:
    python C:\\p2027_148\\scripts\\agent_metrics_tracker.py
    python C:\\p2027_148\\scripts\\agent_metrics_tracker.py --conv-id <uuid>
"""
import argparse
import collections
from datetime import datetime
import glob
import json
import os
import re

APP_DATA_DIR = r"C:\Users\codac\.gemini\antigravity"
BRAIN_DIR    = os.path.join(APP_DATA_DIR, "brain")
MCP_DIR      = os.path.join(APP_DATA_DIR, "mcp")
DEFAULT_CONV = "f35d41c7-972c-4be1-8c0d-3e723c513a56"
OUT_MD       = r"C:\p2027_148\project_docs\agent_metrics_report.md"
OUT_JSON     = r"C:\p2027_148\project_docs\agent_metrics_summary.json"


def parse_iso(ts):
    if not ts:
        return None
    ts = ts.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(ts)
    except Exception:
        return None


def analyze_transcript(conv_id):
    path = os.path.join(BRAIN_DIR, conv_id, ".system_generated", "logs", "transcript.jsonl")
    if not os.path.isfile(path):
        return None

    stats = {
        "conv_id": conv_id,
        "user_turns": 0,
        "planner_turns": 0,
        "input_tokens": 0,
        "cache_read_tokens": 0,
        "output_tokens": 0,
        "tool_calls": collections.Counter(),
        "models": collections.Counter(),
        "by_date": collections.defaultdict(lambda: {
            "user_turns": 0, "planner_turns": 0,
            "input_tokens": 0, "cache_read_tokens": 0, "output_tokens": 0,
            "tool_calls": 0, "timestamps": []
        }),
        "timestamps": [],
        "subagents": [],
    }

    seen_sub_ids = set()
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue

            t = obj.get("type")
            dt = parse_iso(obj.get("created_at"))
            date_key = dt.strftime("%Y-%m-%d") if dt else "unknown"
            if dt:
                stats["timestamps"].append(dt)
                stats["by_date"][date_key]["timestamps"].append(dt)

            if t == "USER_INPUT":
                stats["user_turns"] += 1
                stats["by_date"][date_key]["user_turns"] += 1
            elif t == "PLANNER_RESPONSE":
                stats["planner_turns"] += 1
                stats["by_date"][date_key]["planner_turns"] += 1

                inp = int(obj.get("input_tokens") or 0)
                cac = int(obj.get("cache_read_tokens") or 0)
                out = int(obj.get("output_tokens") or 0)
                stats["input_tokens"] += inp
                stats["cache_read_tokens"] += cac
                stats["output_tokens"] += out
                stats["by_date"][date_key]["input_tokens"] += inp
                stats["by_date"][date_key]["cache_read_tokens"] += cac
                stats["by_date"][date_key]["output_tokens"] += out

                mdl = obj.get("model") or "unknown"
                stats["models"][mdl] += 1

                tcs = obj.get("tool_calls") or []
                for tc in tcs:
                    name = tc.get("name") or tc.get("tool_name") or "unknown"
                    stats["tool_calls"][name] += 1
                    stats["by_date"][date_key]["tool_calls"] += 1

            # Discover spawned subagent conversation IDs from any line mentioning invoke_subagent result
            raw_str = json.dumps(obj)
            if "conversationId" in raw_str or "conversation_id" in raw_str:
                for m in re.findall(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", raw_str):
                    if m != conv_id and m not in seen_sub_ids:
                        sub_path = os.path.join(BRAIN_DIR, m, ".system_generated", "logs", "transcript.jsonl")
                        if os.path.isfile(sub_path):
                            seen_sub_ids.add(m)
                            stats["subagents"].append(m)

    # Calculate active wall-clock minutes (splitting sessions when gap > 20 minutes)
    def calc_active_minutes(ts_list, gap_min=20.0):
        if len(ts_list) < 2:
            return 0.0
        ts_sorted = sorted(ts_list)
        total_sec = 0.0
        for a, b in zip(ts_sorted, ts_sorted[1:]):
            diff = (b - a).total_seconds()
            if 0 < diff <= gap_min * 60.0:
                total_sec += diff
        return round(total_sec / 60.0, 1)

    stats["active_minutes"] = calc_active_minutes(stats["timestamps"])
    for dk, d in stats["by_date"].items():
        d["active_minutes"] = calc_active_minutes(d["timestamps"])
        del d["timestamps"]
    del stats["timestamps"]
    return stats


def scan_mcp_servers():
    servers = {}
    if not os.path.isdir(MCP_DIR):
        return servers
    for entry in sorted(os.listdir(MCP_DIR)):
        srv_dir = os.path.join(MCP_DIR, entry)
        if os.path.isdir(srv_dir):
            tools = sorted(
                os.path.splitext(os.path.basename(p))[0]
                for p in glob.glob(os.path.join(srv_dir, "*.json"))
            )
            servers[entry] = tools
    return servers


def fmt_m(n):
    if n >= 1_000_000:
        return f"{n/1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n/1_000:.1f}K"
    return str(n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conv-id", default=DEFAULT_CONV, help="Primary conversation UUID to analyze")
    args = ap.parse_args()

    main_stats = analyze_transcript(args.conv_id)
    if not main_stats:
        raise SystemExit(f"Transcript not found for {args.conv_id}")

    sub_stats_list = []
    for sid in main_stats["subagents"]:
        st = analyze_transcript(sid)
        if st:
            sub_stats_list.append(st)

    mcp_servers = scan_mcp_servers()

    # Totals (Main + Subagents): input_tokens = uncached new input; total_prompt = input + cache_read
    tot_new_inp = main_stats["input_tokens"] + sum(s["input_tokens"] for s in sub_stats_list)
    tot_cac = main_stats["cache_read_tokens"] + sum(s["cache_read_tokens"] for s in sub_stats_list)
    tot_inp = tot_new_inp + tot_cac
    tot_out = main_stats["output_tokens"] + sum(s["output_tokens"] for s in sub_stats_list)
    cache_hit_pct = (100.0 * tot_cac / tot_inp) if tot_inp > 0 else 0.0
    tot_turns = main_stats["planner_turns"] + sum(s["planner_turns"] for s in sub_stats_list)
    tot_tools = sum(main_stats["tool_calls"].values()) + sum(sum(s["tool_calls"].values()) for s in sub_stats_list)

    all_tools = collections.Counter(main_stats["tool_calls"])
    for s in sub_stats_list:
        all_tools.update(s["tool_calls"])

    summary = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "primary_conversation_id": args.conv_id,
        "subagent_count": len(sub_stats_list),
        "totals": {
            "user_prompts": main_stats["user_turns"],
            "planner_turns_all_agents": tot_turns,
            "tool_calls_all_agents": tot_tools,
            "active_minutes_main": main_stats["active_minutes"],
            "active_hours_main": round(main_stats["active_minutes"] / 60.0, 2),
            "input_tokens_total": tot_inp,
            "cache_read_tokens_total": tot_cac,
            "uncached_input_tokens_total": tot_new_inp,
            "cache_hit_rate_pct": round(cache_hit_pct, 1),
            "output_tokens_total": tot_out,
        },
        "models_main": dict(main_stats["models"]),
        "top_tools": all_tools.most_common(12),
        "by_date_main": dict(sorted(main_stats["by_date"].items())),
        "subagents": [
            {
                "conv_id": s["conv_id"],
                "planner_turns": s["planner_turns"],
                "tool_calls": sum(s["tool_calls"].values()),
                "active_minutes": s["active_minutes"],
                "input_tokens": s["input_tokens"],
                "cache_read_tokens": s["cache_read_tokens"],
                "output_tokens": s["output_tokens"],
            }
            for s in sub_stats_list
        ],
        "mcp_servers": mcp_servers,
    }

    os.makedirs(os.path.dirname(OUT_MD), exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)

    # Build clean Markdown report
    lines = [
        "# Project p-2027-148 — Agent Development Metrics, Token Usage & MCP Audit",
        "",
        f"**Generated:** `{summary['generated_at']}` (Local zero-token script: `scripts/agent_metrics_tracker.py`)  ",
        f"**Primary Conversation:** `{args.conv_id}` (+ `{len(sub_stats_list)}` specialized subagents)",
        "",
        "---",
        "",
        "## 1. Executive Summary (Exact Measured Totals from Transcripts)",
        "",
        "| Metric | Value | Notes |",
        "|---|---|---|",
        f"| **Active Development Time (Wall-Clock)** | **{summary['totals']['active_hours_main']} hours** (`{main_stats['active_minutes']} min`) | Session-aware (gaps > 20 min excluded) |",
        f"| **User Prompts (Ahiya)** | `{main_stats['user_turns']}` | Across HLS, RTL Sim, Docs, Git & Physical EVB |",
        f"| **Total Agent Reasoning Turns** | `{tot_turns}` | Main orchestrator + `{len(sub_stats_list)}` subagents |",
        f"| **Total Autonomous Tool Calls** | `{tot_tools}` | Shell, File I/O, Subagents, GitHub, Google Docs |",
        f"| **Total Input Tokens (Incl. Cache)** | **`{fmt_m(tot_inp)}`** (`{tot_inp:,}`) | Exact API usage from transcript logs |",
        f"| **Prompt Cache Hits (`cache_read`)** | **`{fmt_m(tot_cac)}`** (**`{cache_hit_pct:.1f}%`** hit rate) | Massive cost & latency savings via context caching |",
        f"| **Uncached New Input Tokens** | **`{fmt_m(tot_new_inp)}`** (`{tot_new_inp:,}`) | Net new tokens processed |",
        f"| **Total Output Tokens Generated** | **`{fmt_m(tot_out)}`** (`{tot_out:,}`) | C++ HLS, Verilog, Tcl, Python, C, PDFs, Docs |",
        "",
        "---",
        "",
        "## 2. Daily Development Timeline (Main Orchestrator)",
        "",
        "| Date | Active Time | User Prompts | Agent Turns | Tool Calls | Input Tokens | Cache Hit | Output Tokens |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for dk, d in sorted(main_stats["by_date"].items()):
        d_tot = d["input_tokens"] + d["cache_read_tokens"]
        ch = (100.0 * d["cache_read_tokens"] / d_tot) if d_tot else 0.0
        lines.append(
            f"| `{dk}` | {d['active_minutes']} min | {d['user_turns']} | {d['planner_turns']} | {d['tool_calls']} "
            f"| {fmt_m(d_tot)} | {ch:.1f}% | {fmt_m(d['output_tokens'])} |"
        )

    lines += [
        "",
        "---",
        "",
        "## 3. Specialized Subagents Breakdown",
        "",
        "| # | Subagent ID | Active Time | Turns | Tool Calls | Input Tokens | Output Tokens |",
        "|---:|---|---:|---:|---:|---:|---:|",
    ]
    for i, s in enumerate(sub_stats_list, 1):
        lines.append(
            f"| {i} | `{s['conv_id'][:8]}...` | {s['active_minutes']} min | {s['planner_turns']} | "
            f"{sum(s['tool_calls'].values())} | {fmt_m(s['input_tokens'])} | {fmt_m(s['output_tokens'])} |"
        )

    lines += [
        "",
        "---",
        "",
        "## 4. Tool Usage Distribution (All Agents)",
        "",
        "| Tool | Calls |",
        "|---|---:|",
    ]
    for name, cnt in all_tools.most_common(12):
        lines.append(f"| `{name}` | {cnt} |")

    lines += [
        "",
        "---",
        "",
        "## 5. Configured MCP Servers & Tool Integrations",
        "",
    ]
    for srv, tools in mcp_servers.items():
        lines.append(f"- **`{srv}`** ({len(tools)} tools): " + ", ".join(f"`{t}`" for t in tools))

    lines += [
        "",
        "### Practical Engineering Takeaway (MCP vs. Direct CLI)",
        "- **MCP Servers (`vivado-vitis`)** provide structured JSON schemas and managed async job tracking (`job_list`, `job_status`, `vivado_build`, `vivado_read_reports`, `vitis_hls_run`) — ideal for standardized synthesis, simulation, and report parsing.",
        "- **Direct CLI / Tcl (`vivado.bat`, `xsct.bat`, `aarch64-none-elf-gcc`)** remained essential for custom low-level hardware bring-up (e.g., Avnet Ultra96-V2 JTAG `psu_init` + `psu_ps_pl_isolation_removal` + bare-metal LPDDR4 DMA verification).",
        "- **Hybrid Workflow Recommendation:** Use MCP/Plugin CLIs (`vivado-vitis`, `github`, `gdocs`) for structured workflows and Git/Docs automation, combined with deterministic Tcl/Python scripts for low-level board bring-up and bit-exact verification.",
        "",
        "---",
        "*Re-run anytime with zero AI token cost:* `python C:\\p2027_148\\scripts\\agent_metrics_tracker.py`",
    ]

    with open(OUT_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("=================================================================")
    print("  ZERO-COST AGENT METRICS REPORT GENERATED")
    print("=================================================================")
    print(f"  Active Time (Main)  : {summary['totals']['active_hours_main']} hours ({main_stats['active_minutes']} min)")
    print(f"  User Prompts        : {main_stats['user_turns']}")
    print(f"  Total Turns         : {tot_turns} (Main + {len(sub_stats_list)} subagents)")
    print(f"  Total Tool Calls    : {tot_tools}")
    print(f"  Total Input Tokens  : {fmt_m(tot_inp)} (Cache Hit: {cache_hit_pct:.1f}%)")
    print(f"  Uncached New Input  : {fmt_m(tot_new_inp)}")
    print(f"  Total Output Tokens : {fmt_m(tot_out)}")
    print(f"  MCP Servers Found   : {list(mcp_servers.keys())}")
    print(f"  Report saved to     : {OUT_MD}")
    print("=================================================================")


if __name__ == "__main__":
    main()

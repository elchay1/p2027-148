# Block 00 Specification — `evt3_decoder`

**Version:** 1.0 (Frozen)  
**Target Device:** `xczu3eg-sbva484-1-e` (Ultra96-V2)  
**Toolchain:** Vitis HLS 2022.2 / Vivado 2022.2  
**Target Clock:** `100 MHz` (`10.0 ns` period; Matan's MicroBlaze clock `pl_clk0`)  
**Baseline Reference:** `evt3-fpga-main` (`evt3_decoder_fsm.cpp` & `timestamp_semantics.md`)

---

## 1. Functional Overview

`evt3_decoder` is a stateful, continuous-streaming HLS core that decodes 16-bit compressed **EVT3** tokens into 64-bit `(x, y, p, timestamp_us)` events directly compatible with **Block 01 (`01_async_to_sync`)**.

### Improvements over Baseline `evt3-fpga-main`
1. **Persistent State Across DMA Chunks:** All context registers (`current_y`, `current_x_base`, `current_pol`, `time_high`, `time_low`, `current_t_raw`, `time_high_wrap_offset`, `last_time_high`, `last_time_high_valid`, `timestamp_shift_base`, `timestamp_shift_valid`) are retained in `static` registers across calls unless `EVT3_FLAG_RESET_STATE` is asserted.
2. **Removed Redundant Vector Unroll Loops:** `EMIT_VECT12` and `EMIT_VECT8` directly test `vector_valid[vector_idx]` at `II = 1` without the dead `for (i = 0; i < 12; i++)` unrolled loop.
3. **MicroBlaze AXI4-Lite Control & Telemetry:** Supports `flags` configuration and reports `words_consumed_o`, `events_emitted_o`, `ignored_words_o`, `wrap_count_o`, and `status_o`, plus `interrupt` (`ap_done`).
4. **Safe End-of-Stream Signaling:** Controlled via `EVT3_FLAG_EMIT_END_PKT`. When set, emits a dedicated end packet (`TDATA=0, TUSER[0]=1, TLAST=1`) after all events of the last input word are emitted. When cleared (continuous streaming into downstream FIFO), suppresses the end packet so downstream `async_to_sync` sees a seamless event stream.

---

## 2. Input Data Contract (`s_axis_words` — 16-bit EVT3)

Declared as `hls::stream<ap_axiu<16, 0, 0, 0>>`:
- `TDATA[15:12]`: 4-bit EVT3 word type (`typ`)
- `TDATA[11:0]`: 12-bit payload (`payload`)
- `TLAST`: `1` on the final 16-bit word of this DMA chunk/invocation.

### Supported EVT3 Word Types (100% compatible with `evt3-fpga-main`)
| `typ` | Name | Action |
|---|---|---|
| `0x0` | `EVT_ADDR_Y` | `current_y = payload[10:0]` |
| `0x2` | `EVT_ADDR_X` | `current_pol = payload[11]`, emit 1 event at `(payload[10:0], current_y, current_pol, t_out)` |
| `0x3` | `VECT_BASE_X` | `current_pol = payload[11]`, `current_x_base = payload[10:0]` |
| `0x4` | `VECT_12` | For `idx = 0..11`: if `payload[idx] == 1`, emit event at `x = (current_x_base + idx) & 0x7FF`, then `current_x_base = (current_x_base + 12) & 0x7FF` |
| `0x5` | `VECT_8` | For `idx = 0..7`: if `payload[idx] == 1`, emit event at `x = (current_x_base + idx) & 0x7FF`, then `current_x_base = (current_x_base + 8) & 0x7FF` |
| `0x6` | `EVT_TIME_LOW` | `time_low = payload[11:0]`; recompute `current_t_raw` |
| `0x8` | `EVT_TIME_HIGH` | Detect 24-bit wrap (`if last_time_high_valid && new_high < last_time_high: wrap_offset += 16777216; wrap_count++`); update `time_high`, `last_time_high`, `current_t_raw`; on first `EVT_TIME_HIGH`, set `timestamp_shift_base = current_t_raw - 4096` (mod $2^{40}$) and `timestamp_shift_valid = true` |
| Other | Ignored | No event emitted; increment `ignored_words_o` |

---

## 3. Timestamp Semantics (Bit-Exact to `evt3-fpga-main`)
All timestamp arithmetic uses **40-bit unsigned wrap-around** (`ap_uint<40>`, mask `0xFFFFFFFFFF`):
- `current_t_raw = (time_high_wrap_offset + (time_high << 12) + time_low) & 0xFFFFFFFFFF`
- On first `EVT_TIME_HIGH` since state reset:
  `timestamp_shift_base = (current_t_raw - 4096) & 0xFFFFFFFFFF`
  `timestamp_shift_valid = true`
- Output timestamp for every emitted event:
  `t_out = timestamp_shift_valid ? ((current_t_raw - timestamp_shift_base) & 0xFFFFFFFFFF) : current_t_raw`

---

## 4. Output Data Contract (`m_axis_events` — 64-bit Unpacked Event)

Declared as `hls::stream<ap_axiu<64, 1, 0, 0>>` (identical bit layout to Block 01 `01_async_to_sync` input):

| Bits | Width | Field | Value (Normal Event) | Value (End Packet) |
|---|---:|---|---|---|
| `10:0` | 11 | `x` | `x` (`0..2047`, sensor `0..1279`) | `0` |
| `21:11` | 11 | `y` | `y` (`0..2047`, sensor `0..719`) | `0` |
| `22` | 1 | `p` | Polarity (`0` or `1`) | `0` |
| `62:23` | 40 | `timestamp` | `t_out` (microseconds) | `0` |
| `63` | 1 | `reserved` | `0` | `0` |
| `TUSER[0]` | 1 | `end_marker` | `0` | `1` |
| `TLAST` | 1 | `last` | `0` | `1` |
| `TKEEP/TSTRB` | 8 | byte enables | `0xFF` | `0xFF` |

---

## 5. Control & Telemetry Interface (`S_AXI_LITE` for MicroBlaze)

Top-level C++ signature:
```cpp
void evt3_decoder(
    hls::stream<axis_evt3_word_t>  &s_axis_words,
    hls::stream<axis_evt3_event_t> &m_axis_events,
    uint32_t flags,
    uint32_t &words_consumed_o,
    uint32_t &events_emitted_o,
    uint32_t &ignored_words_o,
    uint32_t &wrap_count_o,
    uint32_t &status_o
);
```

### Configuration Flags (`flags` bitmask)
| Bit | Constant | Default | Meaning |
|---:|---|---:|---|
| `0` | `EVT3_FLAG_RESET_STATE` | `1` (chunk 0) / `0` (chunk > 0) | If `1`, reset all internal decoder state before reading `s_axis_words`. If `0`, preserve state from previous chunk. |
| `1` | `EVT3_FLAG_EMIT_END_PKT` | `1` | If `1`, emit the explicit `(TDATA=0, TUSER=1, TLAST=1)` end packet after processing the `TLAST` input word. |

### Status Flags (`status_o` bitmask)
| Bit | Constant | Meaning |
|---:|---|---|
| `0` | `EVT3_STATUS_SHIFT_VALID` | `1` if at least one `EVT_TIME_HIGH` has been observed (origin shift active). |
| `1` | `EVT3_STATUS_WRAP_SEEN` | `1` if at least one 24-bit `EVT_TIME_HIGH` rollover occurred during this call. |
| `2` | `EVT3_STATUS_END_EMITTED` | `1` if the explicit end packet (`TUSER=1, TLAST=1`) was emitted. |

---

## 6. Performance & Hardware Requirements
- **Clock:** `100 MHz` (`10.0 ns` period, `WNS ≥ 0 ns`).
- **Pipeline:** `main_fsm` loop achieves `II = 1` (1 input word or 1 vector bit per clock cycle).
- **Resources:** Minimal footprint (< 2% of XCZU3EG LUT/FF, 0 DSP, 0 BRAM).
- **Verification:** **100% Bit-Exact** against `golden_evt3_decoder.py` across single-chunk, multi-chunk continuous streaming, 24-bit wrap, vector expansion (`VECT_12`/`VECT_8`), and edge cases in both C-Sim and Verilog RTL Co-Sim.

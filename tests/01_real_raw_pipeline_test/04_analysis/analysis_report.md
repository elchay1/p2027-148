# Real `Tagged_data` Autonomous 2-Block Pipeline Analysis Report

**Final Verification Verdict:** `PASS — 100% 3-WAY BIT-EXACT (Verilog RTL == HLS C-Sim == Python Golden)`
**Source Recording:** `camera0_250120_093243.raw` (Prophesee / Sony IMX636, 1280×720, EVT 3.0)
**Matching Ground Truth:** `camera0_250120_093243.npy`
**Hardware Under Test:** Actual unmodified exported Verilog IPs (`evt3_decoder.v` → AXI4-Stream 64b → `async_to_sync_stream.v`) simulated in **Vivado 2022.2 XSim** + C-Sim in **Vitis HLS 2022.2**

---

## 1. Independent 3-Way Bit-Exact Verification

The saved hardware output files (`03_outputs/hw_rtl_tokens.bin` from Vivado XSim Verilog RTL and `03_outputs/hw_pipeline_tokens.bin` from Vitis HLS C-Sim) were independently loaded and compared bit-for-bit against the chained Python Golden Model (`Evt3DecoderGolden` → `golden_async_to_sync`):

- **Vivado 2022.2 Verilog RTL vs Python Golden Model:** `100% BIT-EXACT (0 mismatches across 2822 tokens)`
- **Vitis HLS 2022.2 C-Sim vs Python Golden Model:** `100% BIT-EXACT (0 mismatches across 2822 tokens)`
- **Vivado Verilog RTL vs Vitis HLS C-Sim:** `100% IDENTICAL`
- **All 10 AXI-Lite Hardware Telemetry Registers Match:** `YES (10/10 PASS)`

| Hardware Telemetry Register | Vivado Verilog RTL | Vitis HLS C-Sim | Python Golden Model | Status |
| :--- | ---: | ---: | ---: | :---: |
| `b00_words_consumed` | 60,000 | 60,000 | 60,000 | PASS |
| `b00_events_emitted` | 2,339 | 2,339 | 2,339 | PASS |
| `b00_ignored_words` | 20,544 | 20,544 | 20,544 | PASS |
| `b00_wrap_count` | 0 | 0 | 0 | PASS |
| `b00_status` | 5 | 5 | 5 | PASS |
| `b01_events_emitted` | 2,339 | 2,339 | 2,339 | PASS |
| `b01_bins_emitted` | 483 | 483 | 483 | PASS |
| `b01_empty_bins_emitted` | 5 | 5 | 5 | PASS |
| `b01_total_tokens` | 2,822 | 2,822 | 2,822 | PASS |
| `b01_status` | 0 | 0 | 0 | PASS |

---

## 2. Autonomous Pipeline Proof & Real-Time FPGA Performance (`100 MHz`)

In Vivado 2022.2 XSim, both Verilog IPs were configured once via their `s_axi_control` AXI4-Lite registers (identical to MicroBlaze startup) and then streamed **60,000 raw 16-bit EVT3 words** continuously with **zero CPU intervention** between Block 00 and Block 01b:

- **Total RTL Pipeline Latency:** **`62,358` clock cycles** @ `100 MHz` = **`0.6236 ms`** (`623.58 µs`)
- **Block 00 `ap_done` Interrupt:** `62,350` cycles | **Block 01b `ap_done` Interrupt:** `62,358` cycles
- **Inter-Block Pipeline Overlap Proof:** Block 01b finished just **`8` clock cycles (`80 ns`)** after Block 00! This proves both blocks ran **fully concurrently in hardware** as a true streaming pipe (`II ≈ 1`), transferring **`2,340` 64-bit AXI4-Stream beats** (`2,339` events + `1` explicit `TUSER=1, TLAST=1` end marker) with zero drops.
- **Real Camera Footage Duration Processed:** **`482.115 ms`** (`483` synchronous `1 ms` bins)
- **Real-Time Speedup Factor:** **`773.1× faster than real time!`** (Effective raw EVT3 ingestion throughput: **`96.22 Mwords/sec`**)

---

## 3. Real Sony IMX636 EVT3 Stream & Synchronous Binning Analysis

- **Raw Input Slice:** `60,000` 16-bit EVT3 words (`120,000` bytes = `1.972%` of `camera0_250120_093243.raw` after stripping the 289-byte `% ... % end` ASCII header).
- **Real Camera Metadata Words Cleanly Ignored by Block 00:** `20,544` words (`34.2%` of stream — `0x7 CONTINUED_4`: 4,826, `0xE OTHERS`: 6,066, `0xF CONTINUED_12`: 9,652). Block 00 skipped all of them cleanly while preserving timestamp and coordinate context!
- **Decoded Valid Events:** `2,339` events
  - Polarity Split: **`ON (p=1)` = `599` (25.6%)** | **`OFF (p=0)` = `1,740` (74.4%)**
  - Spatial Bounds (1280×720 sensor): **`x ∈ [0, 1278]`**, **`y ∈ [0, 719]`** (100% valid within sensor frame)
- **Camera Timestamp Span:** `6,533 µs` → `488,648 µs` (**`482.115 ms`**)
- **Synchronous `1 ms` Bins Emitted (`TUSER=1` Closing/Empty Ticks):** `483` bins
  - **Active Bins (≥1 event):** `478` bins (`99.0%`)
  - **Empty Bins (Empty-Tick `TDATA=0, TUSER=1` injected):** `5` bins (`1.0%`) at bin indices `[130, 142, 147, 228, 438]` (max streak = `1` ms)
  - **Events per `1 ms` Bin:** min=`0`, avg=`4.84`, max peak=`12`

**Top 5 Busiest `1 ms` Bins in Output Stream:**

| Bin Index | Camera Time Window (µs) | Events | ON | OFF | Spatial Span `(x, y)` |
| ---: | :--- | ---: | ---: | ---: | :--- |
| 411 | `417,533 .. 418,533` | **12** | 2 | 10 | `x:[91..1251], y:[51..544]` |
| 69 | `75,533 .. 76,533` | **11** | 3 | 8 | `x:[90..1251], y:[67..690]` |
| 201 | `207,533 .. 208,533` | **11** | 3 | 8 | `x:[21..1251], y:[36..648]` |
| 281 | `287,533 .. 288,533` | **11** | 3 | 8 | `x:[91..1251], y:[4..353]` |
| 29 | `35,533 .. 36,533` | **10** | 3 | 7 | `x:[74..1254], y:[6..262]` |

---

## 4. Correlation with Matching Ground Truth Bounding Boxes (`camera0_250120_093243.npy`)

To verify that the hardware pipeline's decoded `(x, y, p)` coordinates and `1 ms` timestamps actually preserve the real flying target, we correlated the hardware output tokens (in 50 ms windows) against the labeled `.npy` Ground Truth bounding boxes:

| GT Timestamp (ms) | Class | BBox `(x, y, w×h)` | Events in 50ms Window | Events Inside BBox | % Inside BBox | Target/Background Density Ratio |
| ---: | :--- | :--- | ---: | ---: | ---: | ---: |
| 50.0 | `drone` | `(916.8, 360.1, 11.0x5.2)` | 196 | 9 | 4.6% | **775.0×** |
| 100.0 | `drone` | `(925.9, 358.3, 9.9x4.6)` | 255 | 4 | 1.6% | **323.7×** |
| 150.0 | `drone` | `(933.9, 356.4, 9.4x5.4)` | 215 | 3 | 1.4% | **258.5×** |
| 200.0 | `drone` | `(940.0, 354.1, 11.2x6.4)` | 231 | 4 | 1.7% | **228.0×** |
| 250.0 | `drone` | `(945.2, 351.8, 12.8x6.4)` | 269 | 10 | 3.7% | **431.0×** |
| 300.0 | `drone` | `(953.5, 350.0, 12.8x6.4)` | 273 | 11 | 4.0% | **468.7×** |
| 350.0 | `drone` | `(963.2, 347.7, 11.8x5.4)` | 223 | 2 | 0.9% | **129.9×** |
| 400.0 | `drone` | `(969.4, 345.0, 11.8x5.4)` | 241 | 9 | 3.7% | **556.9×** |
| 450.0 | `drone` | `(976.3, 341.9, 12.8x6.4)` | 251 | 11 | 4.4% | **512.2×** |
| 500.0 | `drone` | `(985.6, 339.8, 11.6x6.0)` | 185 | 1 | 0.5% | **71.4×** |

> **Engineering Conclusion:** The two-block FPGA hardware pipeline (`evt3_decoder` → `async_to_sync_stream`) operates **100% autonomously** on real Prophesee/Sony IMX636 `.raw` camera recordings with **zero bit errors**, **773× real-time throughput**, clean rejection of real sensor metadata words (`0x7/0xE/0xF`), accurate 1 ms Empty-Tick injection, and verified spatial-temporal alignment with the labeled target bounding boxes ready for Block 02 (`aoc-fpga v2` SNN/LIF core).


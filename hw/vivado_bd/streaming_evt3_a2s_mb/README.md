# Integrated Streaming System — `bd_streaming_mb_system` (Vivado 2022.2)

**Status:** Validated (`validate_bd_design` = 0 errors, HDL wrapper generated)  
**Target:** Avnet Ultra96-V2 (`xczu3eg-sbva484-1-e`), `100 MHz` (`pl_clk0`), Matan's MicroBlaze Skeleton

## Streaming Pipeline
```text
Shared DDR (16-bit EVT3)
   │  (S_AXI_LPD -> axi_smc)
   ▼
[ axi_dma_0 (MM2S 16-bit) ]
   │  AXI4-Stream 16-bit
   ▼
[ evt3_decoder_0 ]              (1,856 LUT | 1,023 FF | 0 BRAM | 0 DSP | 338 MHz | II=1)
   │  AXI4-Stream 64-bit -> [ axis_fifo_evt3_to_a2s (depth 512) ]
   ▼
[ async_to_sync_stream_0 ]      (2,822 LUT | 1,648 FF | 0 BRAM | 0 DSP | 223 MHz | II=1)
   │  AXI4-Stream 24-bit + TUSER[0] -> [ axis_fifo_a2s_to_aoc (depth 512) ]
   ▼
M_AXIS_TO_AOC_V2                (Ready for Block 02: aoc_v2_core!)
```

## MicroBlaze Address Map (Matan's Convention)
| Peripheral | Base Address | Range | Role |
|---|---:|---:|---|
| Shared DDR (`zynq_ultra_ps_e_0/S_AXI_LPD`) | `0x20000000` | `512 MB` | Raw EVT3 buffers + MicroBlaze code/data |
| `async_to_sync_stream_0` (`s_axi_control`) | `0xA0000000` | `64 KB` | 1ms binning & Empty-Tick control + telemetry |
| `evt3_decoder_0` (`s_axi_control`) | `0xA0010000` | `64 KB` | Stateful EVT3 decoder control + telemetry |
| `axi_timer_0` (`S_AXI`) | `0xA0020000` | `64 KB` | 100 MHz (10 ns) timer for AT-03 profiling |
| `microblaze_0_axi_intc` (`s_axi`) | `0xA0030000` | `64 KB` | MicroBlaze Interrupt Controller |
| `axi_dma_0` (`S_AXI_LITE`) | `0xA0040000` | `64 KB` | MM2S DMA fetching 16-bit EVT3 from DDR |

## Interrupt Map (`microblaze_0_xlconcat` → `microblaze_0_axi_intc`)
- `IRQ 0`: `async_to_sync_stream_0/interrupt`
- `IRQ 1`: `evt3_decoder_0/interrupt`
- `IRQ 2`: `axi_dma_0/mm2s_introut`
- `IRQ 3`: `axi_timer_0/interrupt`

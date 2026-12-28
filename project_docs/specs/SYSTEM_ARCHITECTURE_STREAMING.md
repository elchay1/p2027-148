# System Architecture — Project p-2027-148

## High-Level Target Pipeline (Standalone PL Detection IP)

```mermaid
flowchart LR
    DDR[(Shared DDR Memory)] <-->|M_AXI 64-bit| B1["Block 1: async_to_sync\n(DDR Reader + 1ms Binning\n+ Empty-Tick Injector)"]
    B1 -->|"AXI4-Stream 24-bit\nTDATA={p,y,x}, TUSER[0]=tick"| B2["Block 2: aoc_v2_core\n(220-cell LIF Proposer +\n49->32->2 Q8.8 Rejector)"]
    B2 -->|"AXI4-Stream 128-bit\nDetection Records"| S2MM["AXI DMA S2MM / Output"]
    S2MM -->|M_AXI| DDR
    MB["MicroBlaze Bare-Metal\nController (Local BRAM)"] -->|AXI4-Lite Control| B1
    MB -->|AXI4-Lite Control| B2
    MB -->|AXI4-Lite Control| S2MM
    MB -->|IRQ_OUT| EXT["External Tracking / Host"]
```

> **Note on EVT3 Decoding:** In Phase 2 (Block 1), `async_to_sync` reads already-unpacked 64-bit event words (identical to the output word layout of `evt3-fpga`) directly from DDR via `M_AXI` so that the binning, empty-tick leak preservation, and `aoc v2` streaming contract can be verified end-to-end first. Later, `evt3_decoder` can feed either DDR or directly into the streaming pipeline using the exact same 64-bit event format.

## System-Wide Specifications (from Preliminary Report `pre-2027-148`)
- **Device:** Xilinx Zynq UltraScale+ `xczu3eg-sbva484-1-e` (Avnet Ultra96-V2)
- **Toolchain:** AMD Xilinx Vivado & Vitis HLS **2022.2**
- **Target Clock:** ≥ 100 MHz (`10.0 ns` period; `WNS ≥ 0`)
- **Latency Budget:** < 1 ms per 1 ms event window (< 100,000 cycles at 100 MHz)
- **Resource Budget:** < 50% of XCZU3EG LUT, FF, BRAM36, DSP
- **Dynamic Power:** ≤ 2.5 W
- **Functional Accuracy:** 100% Bit-Exact equivalence to the integer Golden Model

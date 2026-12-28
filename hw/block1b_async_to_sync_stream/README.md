# Block #1b: `async_to_sync_stream` (Streaming AXI4-Stream Variant)

Direct streaming counterpart to `hw/block1_async_to_sync` (`m_axi` DDR reader). Receives 64-bit decoded events directly from `hw/block0_evt3_decoder` over AXI4-Stream (via a 512-deep FIFO, zero DDR round-trip), performs 1 ms synchronous binning with automatic Empty-Tick (`TUSER[0]=1, TDATA=0`) injection, and outputs 24-bit AOC v2 tokens.

## Verified Results (`xczu3eg-sbva484-1-e` @ 100 MHz, Vitis HLS 2022.2)
- **C-Sim & Verilog RTL Co-Sim:** 9/9 PASS (bit-exact)
- **Resources:** 2,822 LUT (3.99%) | 1,648 FF (1.17%) | 0 BRAM | 0 DSP
- **Estimated Fmax:** **223.46 MHz** (`4.475 ns`), `II = 1`
- **Chained Real-RAW Verilog RTL Test (`Tagged_data`, 60,000 words):** 2,822/2,822 tokens 100% bit-exact, `62,358` cycles (`0.6236 ms` for `482.115 ms` footage = **773.1x real-time**).

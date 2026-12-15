# Block #1 — Async-to-Sync DDR Reader (`hw/block1_async_to_sync/`)

First pipeline block:
- Reads event records from DDR over **AXI4 Memory-Mapped Master**.
- Synchronizes asynchronous event timestamps to a deterministic time base (closing-tick / zero-event injection — exact signaling to be locked with Dr. Erez Manor).
- Outputs synchronized event stream over **AXI4-Stream** to Block #2.

# Block 00 (`evt3_decoder`) Independent QA Report — `COSIM`

**Overall Verdict:** **PASS** (`8/8` cases 100% Bit-Exact)

| Case | Verdict | Words | Events | Ignored | Wraps | Total Pkts | Status |
|---|---:|---:|---:|---:|---:|---:|---:|
| `01_single_events_basic` | **PASS** | 17 | 8 | 0 | 0 | 9 | 5 |
| `02_vect12_and_vect8_expansion` | **PASS** | 15 | 41 | 0 | 0 | 42 | 5 |
| `03_time_high_24bit_wrap` | **PASS** | 21 | 7 | 0 | 2 | 8 | 7 |
| `04_ignored_words_and_pre_high` | **PASS** | 20 | 5 | 11 | 0 | 6 | 5 |
| `05_multichunk_part1` | **PASS** | 9 | 2 | 0 | 0 | 3 | 5 |
| `06_multichunk_part2_persist` | **PASS** | 7 | 8 | 0 | 1 | 9 | 7 |
| `07_stream_no_end_pkt` | **PASS** | 9 | 10 | 0 | 0 | 10 | 1 |
| `08_dense_burst_stress` | **PASS** | 1000 | 3052 | 24 | 1 | 3053 | 7 |

## Key Verification Highlights
- **Multi-Chunk State Persistence (`05_multichunk_part1` → `06_multichunk_part2_persist`):** Verified `RESET_STATE=0` preserves `y`, `x_base`, `polarity`, `time_high`, `wrap_offset`, and `shift_base` across DMA chunk boundaries.
- **24-Bit Timestamp Rollover (`03_time_high_24bit_wrap`):** Verified 2 consecutive `2^24 us` wraps (`wrap_count=2`).
- **Zero-Event Safety (`01_single_events_basic`):** Verified valid `(0,0,0,0)` event with `TUSER=0` is cleanly distinguished from end packet (`TUSER=1, TLAST=1`).

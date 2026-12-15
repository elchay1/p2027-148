# Python Golden Model & Verification Vectors (`golden/`)

Authoritative fixed-point algorithmic reference derived from Dolev's Few-Spike Detector model:
- Input event test vectors & timestamp edge cases (empty bins, bursts, idle gaps)
- Bit-exact reference outputs for each hardware block (`sanity_demo`, `block1_async_to_sync`, `block2_snn_detector`)
- Automated comparison scripts invoked by the Verifier Agent (`hw-verifier`)

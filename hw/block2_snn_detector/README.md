# Block #2 — Few-Spike SNN Detector (`hw/block2_snn_detector/`)

Clean Vitis HLS 2022.2 fixed-point hardware implementation of the Few-Spike Detector:
- **Stage A:** 20×11 LIF-Grid Proposer generating 7×7×25 spike windows.
- **Stage B:** 49→32→2 Temporal Spiking Rejector.
- **Output:** 128-bit timestamped tracking-vector metadata records, **bit-exact** to the Python Golden Model.

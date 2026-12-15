# Sanity Demo Block (`hw/sanity_demo/`)

Minimal AXI4-Stream hardware block used to verify the end-to-end automated workflow:
1. Python golden script generates test vectors & expected outputs.
2. Vitis HLS 2022.2 runs headless C-Sim, C-Synth (100 MHz / `xczu3eg-sbva484-1-e`), and IP Export.
3. Verifier compares RTL/HLS outputs bit-exact against the Python golden output.

<#
.SYNOPSIS
    End-to-end automated verification flow for Block #1 (async_to_sync_ddr_reader):
      1. Generate 6 golden test cases (Python)
      2. Run Vitis HLS 2022.2: C-Sim + C-Synth @ 100 MHz + Verilog RTL Co-Sim + Export IP
      3. Run independent bit-exact Python verifier on BOTH C-Sim AND RTL Co-Sim raw dumps
      4. Run Vivado 2022.2 headless Block Design integration & validation
#>
$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PSScriptRoot))
$tcFile   = Join-Path $repoRoot "work\toolchain_paths.json"
if (-not (Test-Path $tcFile)) {
    & (Join-Path $repoRoot "scripts\discover_toolchain.ps1")
}
$tc = Get-Content $tcFile -Raw | ConvertFrom-Json

$py       = $tc.tools.python
$vitisHls = $tc.tools.vitis_hls
$vivado   = $tc.tools.vivado

$workDir  = Join-Path $repoRoot "work\block1_async_to_sync"
$vecDir   = Join-Path $workDir "vectors"
New-Item -ItemType Directory -Force -Path $vecDir | Out-Null

Write-Host "=== [1/5] Generating Block #1 Python Golden Model test suite (6 cases) ==="
& $py (Join-Path $repoRoot "golden\block1_async_to_sync_golden.py") generate --out-dir $vecDir
if ($LASTEXITCODE -ne 0) { throw "Golden generation failed" }

Write-Host "=== [2/5] Running Vitis HLS 2022.2 (C-Sim + C-Synth + RTL Co-Sim + Export IP) ==="
Push-Location $workDir
try {
    & $vitisHls -f (Join-Path $repoRoot "hw\block1_async_to_sync\scripts\run_hls.tcl")
    if ($LASTEXITCODE -ne 0) { throw "Vitis HLS failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

Write-Host "=== [3/5] Verifying C-Sim raw dumps bit-exact against Python Golden ==="
& $py (Join-Path $repoRoot "golden\block1_async_to_sync_golden.py") verify --vec-dir $vecDir --tag csim
if ($LASTEXITCODE -ne 0) { throw "C-Sim Golden verification failed" }

Write-Host "=== [4/5] Verifying Verilog RTL Co-Sim raw dumps bit-exact against Python Golden ==="
& $py (Join-Path $repoRoot "golden\block1_async_to_sync_golden.py") verify --vec-dir $vecDir --tag cosim
if ($LASTEXITCODE -ne 0) { throw "RTL Co-Sim Golden verification failed" }

Write-Host "=== [5/5] Running Vivado 2022.2 Headless Block Design Validation ==="
Push-Location $workDir
try {
    & $vivado -mode batch -nojournal -nolog -source (Join-Path $repoRoot "hw\block1_async_to_sync\scripts\test_bd.tcl")
    if ($LASTEXITCODE -ne 0) { throw "Vivado BD validation failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

Write-Host "=== BLOCK #1: ALL 5 AUTOMATED STAGES PASSED (INCLUDING RTL CO-SIM!) ==="

<#
.SYNOPSIS
    End-to-end automated Sanity Demo pipeline:
      1. Generate golden vectors (Python)
      2. Run Vitis HLS 2022.2 (C-Sim, C-Synth @ 100 MHz, IP Export)
      3. Run independent bit-exact Python verifier against raw C-Sim dumps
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

$workDir  = Join-Path $repoRoot "work\sanity_demo"
$vecDir   = Join-Path $workDir "vectors"
New-Item -ItemType Directory -Force -Path $vecDir | Out-Null

Write-Host "=== [1/4] Generating Python Golden Model vectors ==="
& $py (Join-Path $repoRoot "golden\sanity_demo_golden.py") generate --out-dir $vecDir
if ($LASTEXITCODE -ne 0) { throw "Golden generation failed" }

Write-Host "=== [2/4] Running Vitis HLS 2022.2 (C-Sim + C-Synth + Export IP) ==="
Push-Location $workDir
try {
    & $vitisHls -f (Join-Path $repoRoot "hw\sanity_demo\scripts\run_hls.tcl")
    if ($LASTEXITCODE -ne 0) { throw "Vitis HLS failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

Write-Host "=== [3/4] Running Independent Python Bit-Exact Verifier ==="
& $py (Join-Path $repoRoot "golden\sanity_demo_golden.py") verify `
    --vec-dir $vecDir `
    --hw-out (Join-Path $vecDir "hw_csim_out.txt") `
    --hw-status (Join-Path $vecDir "hw_csim_status.json")
if ($LASTEXITCODE -ne 0) { throw "Golden verification failed" }

Write-Host "=== [4/4] Running Vivado 2022.2 Headless Block Design Validation ==="
Push-Location $workDir
try {
    & $vivado -mode batch -nojournal -nolog -source (Join-Path $repoRoot "hw\sanity_demo\scripts\test_bd.tcl")
    if ($LASTEXITCODE -ne 0) { throw "Vivado BD validation failed with exit code $LASTEXITCODE" }
} finally {
    Pop-Location
}

Write-Host "=== ALL 4 STAGES PASSED ==="

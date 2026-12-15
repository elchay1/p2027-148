<#
.SYNOPSIS
    Discovers AMD Xilinx Vivado / Vitis / Vitis HLS 2022.2, Python, and Git paths
    and writes them to work\toolchain_paths.json (gitignored).
#>

param(
    [string]$XilinxRoot = "C:\Xilinx",
    [string]$Version = "2022.2"
)

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $PSScriptRoot
$workDir = Join-Path $repoRoot "work"
if (-not (Test-Path $workDir)) {
    New-Item -ItemType Directory -Path $workDir | Out-Null
}

function Find-FirstExisting {
    param([string[]]$Candidates)
    foreach ($c in $Candidates) {
        if ($c -and (Test-Path $c)) {
            return (Resolve-Path $c).Path
        }
    }
    return $null
}

$vivadoBat   = Find-FirstExisting @("$XilinxRoot\Vivado\$Version\bin\vivado.bat")
$vitisHlsBat = Find-FirstExisting @("$XilinxRoot\Vitis_HLS\$Version\bin\vitis_hls.bat")
$vitisBat    = Find-FirstExisting @("$XilinxRoot\Vitis\$Version\bin\vitis.bat")
$xsctBat     = Find-FirstExisting @("$XilinxRoot\Vitis\$Version\bin\xsct.bat")

# Locate Git
$gitExe = $null
$gitCmd = Get-Command git -ErrorAction SilentlyContinue
if ($gitCmd) {
    $gitExe = $gitCmd.Source
} else {
    $gitExe = Find-FirstExisting @(
        "C:\Program Files\Git\cmd\git.exe",
        "C:\Program Files\Git\bin\git.exe",
        "$env:LOCALAPPDATA\Programs\Git\cmd\git.exe"
    )
}

# Locate real Python (ignore WindowsApps Microsoft Store stub)
$pythonExe = $null
$pyCmd = Get-Command python -ErrorAction SilentlyContinue
if ($pyCmd -and ($pyCmd.Source -notlike "*\WindowsApps\*")) {
    $pythonExe = $pyCmd.Source
}
if (-not $pythonExe) {
    $xilinxPy = Get-ChildItem "$XilinxRoot\Vivado\$Version\tps\win64" -Directory -Filter "python-*" -ErrorAction SilentlyContinue |
        ForEach-Object { Join-Path $_.FullName "python.exe" } |
        Where-Object { Test-Path $_ } |
        Select-Object -First 1
    if ($xilinxPy) {
        $pythonExe = $xilinxPy
    }
}

$paths = [ordered]@{
    generated_at    = (Get-Date).ToString("yyyy-MM-ddTHH:mm:ssK")
    machine         = $env:COMPUTERNAME
    repo_root       = $repoRoot
    work_dir        = $workDir
    xilinx_version  = $Version
    target_part     = "xczu3eg-sbva484-1-e"
    target_clock_ns = 10.0
    tools           = [ordered]@{
        vivado    = $vivadoBat
        vitis_hls = $vitisHlsBat
        vitis     = $vitisBat
        xsct      = $xsctBat
        git       = $gitExe
        python    = $pythonExe
    }
}

$outFile = Join-Path $workDir "toolchain_paths.json"
$paths | ConvertTo-Json -Depth 4 | Set-Content -Path $outFile -Encoding UTF8

Write-Host "Toolchain discovery complete -> $outFile"
foreach ($k in $paths.tools.Keys) {
    $val = $paths.tools[$k]
    if ($val) {
        Write-Host ("  [OK]   {0,-10} : {1}" -f $k, $val)
    } else {
        Write-Host ("  [MISS] {0,-10} : NOT FOUND" -f $k)
    }
}

$missingCore = @("vivado", "vitis_hls", "xsct") | Where-Object { -not $paths.tools[$_] }
if ($missingCore.Count -gt 0) {
    Write-Warning ("Missing core Xilinx $Version tools: " + ($missingCore -join ", "))
    exit 1
}

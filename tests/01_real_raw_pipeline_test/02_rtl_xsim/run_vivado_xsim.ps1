# Run Vivado 2022.2 XSim Verilog RTL Simulation of the 2-Block Autonomous Pipeline
# Uses the ACTUAL unmodified exported Verilog IPs (evt3_decoder + async_to_sync_stream)

$ErrorActionPreference = "Stop"

$VivadoBin = "C:\Xilinx\Vivado\2022.2\bin"
$ProjRoot  = "C:\Users\codac\Desktop\Antigravity_FPGA_Project"
$BuildDir  = "C:\fpga_build\test_real_raw_xsim"
$B00Rtl    = "$ProjRoot\blocks\00_evt3_decoder\05_vivado_ip\ip_repo\evt3_decoder_v1_0\hdl\verilog"
$B01Rtl    = "$ProjRoot\blocks\01b_async_to_sync_stream\05_vivado_ip\ip_repo\async_to_sync_stream_v1_0\hdl\verilog"
$TbFile    = "$ProjRoot\tests\01_real_raw_pipeline_test\02_rtl_xsim\tb_rtl_pipeline.sv"

New-Item -ItemType Directory -Force -Path $BuildDir | Out-Null
Set-Location $BuildDir

# Clean previous xsim work dir
if (Test-Path "$BuildDir\xsim.dir") { Remove-Item -Recurse -Force "$BuildDir\xsim.dir" }

$b00Files = Get-ChildItem -Path $B00Rtl -Filter "*.v" | Select-Object -ExpandProperty FullName
$b01Files = Get-ChildItem -Path $B01Rtl -Filter "*.v" | Select-Object -ExpandProperty FullName

Write-Host "[1/3] Compiling Verilog RTL of Block 00 ($($b00Files.Count) files) and Block 01b ($($b01Files.Count) files) + SV Testbench..."
& "$VivadoBin\xvlog.bat" -sv $b00Files $b01Files $TbFile
if ($LASTEXITCODE -ne 0) { throw "xvlog failed with exit code $LASTEXITCODE" }

Write-Host "[2/3] Elaborating 2-Block RTL Pipeline Snapshot..."
& "$VivadoBin\xelab.bat" -debug typical tb_rtl_pipeline -s sim_rtl_pipeline
if ($LASTEXITCODE -ne 0) { throw "xelab failed with exit code $LASTEXITCODE" }

Write-Host "[3/3] Running Vivado XSim Verilog RTL Simulation on Real Tagged_data RAW..."
& "$VivadoBin\xsim.bat" sim_rtl_pipeline -runall
if ($LASTEXITCODE -ne 0) { throw "xsim failed with exit code $LASTEXITCODE" }

Write-Host "[DONE] Vivado 2022.2 XSim RTL Simulation Finished Successfully!"

# stop_muse_glimmer.ps1 - stop the Muse Glimmer llama-server started by
# start_muse_glimmer.ps1. Verifies the PID file and command line before
# stopping; waits for the port to clear and VRAM to return to idle.
param(
    [string]$Label = 'muse-glimmer-q4_k_xl-ctx32768',
    [int]$Port = 18097,
    [int]$IdleMaxMiB = 3000,
    [int]$WaitSeconds = 90,
    [string]$LogsDir = '',
    [string]$LlamaDir = 'C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin'
)

$ErrorActionPreference = 'Stop'
if (-not $LogsDir) { $LogsDir = Join-Path (Split-Path -Parent $PSScriptRoot) 'logs' }
$pidPath = Join-Path $LogsDir "$Label.pid"
if (-not (Test-Path $pidPath)) { throw "Missing PID file: $pidPath" }
$serverPid = [int](Get-Content $pidPath -Raw).Trim()
$p = Get-CimInstance Win32_Process -Filter "ProcessId=$serverPid" -ErrorAction SilentlyContinue
if (-not $p) {
    Write-Host "PID $serverPid is not running; removing stale PID file." -ForegroundColor Yellow
    Remove-Item $pidPath -ErrorAction SilentlyContinue
    exit 0
}
$exe = Join-Path $LlamaDir 'llama-server.exe'
if ($p.Name -ne 'llama-server.exe' -or $p.ExecutablePath -ne $exe) {
    throw "PID $serverPid is not llama-server.exe from $LlamaDir; refusing to stop."
}
Write-Host "Stopping Muse Glimmer server pid=$serverPid ..." -ForegroundColor Cyan
Stop-Process -Id $serverPid -Force -ErrorAction SilentlyContinue

$deadline = (Get-Date).AddSeconds($WaitSeconds)
$busy = $null
$alive = $true
$vram = 99999
do {
    Start-Sleep -Seconds 2
    $alive = [bool](Get-Process -Id $serverPid -ErrorAction SilentlyContinue)
    $busy = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    $vram = [int](& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1)
} while ((Get-Date) -lt $deadline -and ($alive -or $busy -or $vram -gt $IdleMaxMiB))
if (-not $alive) { Remove-Item $pidPath -ErrorAction SilentlyContinue }
Write-Host ("stopped={0} port_busy={1} vram_used_mib={2}" -f (-not $alive), [bool]$busy, $vram) -ForegroundColor Green

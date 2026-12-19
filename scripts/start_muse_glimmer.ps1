# start_muse_glimmer.ps1 - start Muse Glimmer 1.5 30B (llama.cpp b13510 CUDA)
# for the local audit. Dry run by default; pass -Run to start. Refuses a
# busy port and waits for /health, /v1/models and the VRAM threshold.
param(
    [ValidateSet('Q4_K_XL', 'Q5_K_XL')]
    [string]$Quant = 'Q4_K_XL',
    [int]$Port = 18097,
    [string]$LlamaDir = 'C:\Users\MSI\muse-glimmer-bench\llama-b13510\bin',
    [string]$ModelsDir = 'D:\llm-models\Muse-Glimmer-1.5-30B-GGUF',
    [int]$Context = 32768,
    [int]$GpuLayers = 99,
    [string]$KvType = 'q8_0',
    [int]$Threads = 16,
    [int]$BatchSize = 2048,
    [int]$UbatchSize = 512,
    [int]$Seed = 42,
    [switch]$NoMmapProjOffload,
    [switch]$Dflash,
    [string]$ExtraArgs = '',
    [string]$Label = '',
    [int]$ReadyTimeoutSeconds = 900,
    [int]$MinVramMiB = 15000,
    [switch]$Run
)

$ErrorActionPreference = 'Stop'
$exe = Join-Path $LlamaDir 'llama-server.exe'
$model = switch ($Quant) {
    'Q4_K_XL' { 'Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf' }
    'Q5_K_XL' { 'Muse-Glimmer-1.5-30B-UD-Q5_K_XL.gguf' }
}
$alias = switch ($Quant) {
    'Q4_K_XL' { 'muse-glimmer-1.5-30b-ud-q4_k_xl' }
    'Q5_K_XL' { 'muse-glimmer-1.5-30b-ud-q5_k_xl' }
}
$modelPath = Join-Path $ModelsDir $model
$mmprojPath = Join-Path $ModelsDir 'mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf'
$dflashPath = Join-Path $ModelsDir 'dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf'
if (-not $Label) { $Label = "muse-glimmer-$($Quant.ToLower())-ctx$Context" }
$RepoRoot = Split-Path -Parent $PSScriptRoot
$logs = Join-Path $RepoRoot 'logs'
New-Item -ItemType Directory -Force -Path $logs | Out-Null
$outLog = Join-Path $logs "$Label-stdout.log"
$errLog = Join-Path $logs "$Label-stderr.log"
$pidPath = Join-Path $logs "$Label.pid"
$cfgPath = Join-Path $logs "$Label-launch.json"

foreach ($p in @($exe, $modelPath, $mmprojPath, (Join-Path $LlamaDir 'ggml-cuda.dll'))) {
    if (-not (Test-Path $p)) { throw "Missing required file: $p" }
}
if ($Dflash -and -not (Test-Path $dflashPath)) { throw "Missing DFlash drafter: $dflashPath" }

$busy = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($busy) {
    if ($Run) { throw "Port $Port is already in use (pid $($busy[0].OwningProcess)); refusing to start." }
    Write-Host "Port $Port is already in use (pid $($busy[0].OwningProcess))." -ForegroundColor Yellow
}

$argsList = @(
    '--model', $modelPath,
    '--mmproj', $mmprojPath,
    '--alias', $alias,
    '--host', '127.0.0.1',
    '--port', "$Port",
    '--ctx-size', "$Context",
    '--n-gpu-layers', "$GpuLayers",
    '--threads', "$Threads",
    '--batch-size', "$BatchSize",
    '--ubatch-size', "$UbatchSize",
    '--flash-attn', 'on',
    '--cache-type-k', $KvType,
    '--cache-type-v', $KvType,
    '--jinja',
    '--temp', '1.0',
    '--top-p', '0.95',
    '--top-k', '64',
    '--seed', "$Seed",
    '--parallel', '1'
)
if ($NoMmapProjOffload) { $argsList += '--no-mmproj-offload' }
if ($Dflash) {
    $argsList += @('-md', $dflashPath, '--spec-type', 'draft-dflash2')
}
if ($ExtraArgs) {
    $extra = $ExtraArgs -split '\s+' | Where-Object { $_ -ne '' }
    $argsList += $extra
}

$launch = [ordered]@{
    quant = $Quant
    alias = $alias
    exe = $exe
    llama_build = 'b13510'
    args = $argsList
    model = $modelPath
    mmproj = $mmprojPath
    mmproj_offload = -not $NoMmapProjOffload
    dflash = if ($Dflash) { $dflashPath } else { $null }
    dflash_enabled = [bool]$Dflash
    context = $Context
    kv_type = $KvType
    gpu_layers = $GpuLayers
    threads = $Threads
    batch_size = $BatchSize
    ubatch_size = $UbatchSize
    seed = $Seed
    port = $Port
    host = '127.0.0.1'
    engine_label = "llama.cpp-b13510-Muse-Glimmer-1.5-30B-$Quant"
    started_at = (Get-Date).ToString('s')
}
$launch | ConvertTo-Json -Depth 6 | Set-Content $cfgPath -Encoding utf8

Write-Host 'Muse Glimmer 1.5 30B local audit server' -ForegroundColor Cyan
Write-Host "  quant     : $Quant ($model)"
Write-Host "  alias     : $alias"
Write-Host "  url       : http://127.0.0.1:$Port/v1"
Write-Host "  context   : $Context ; kv=$KvType ; ngl=$GpuLayers ; mmproj=$([bool](-not $NoMmapProjOffload)) ; dflash=$([bool]$Dflash)"
Write-Host "  engine    : $exe"
Write-Host "  config    : $cfgPath"
Write-Host "  stdout    : $outLog"
Write-Host "  stderr    : $errLog (llama.cpp logs go to stderr)"
Write-Host "  command   : $exe $($argsList -join ' ')"

if (-not $Run) {
    Write-Host 'DRY RUN: nothing started. Re-run with -Run.' -ForegroundColor Yellow
    exit 0
}

$env:PATH = $LlamaDir + ';' + $env:PATH
Remove-Item $outLog, $errLog, $pidPath -ErrorAction SilentlyContinue
$proc = Start-Process -FilePath $exe -ArgumentList $argsList -WorkingDirectory $LlamaDir -PassThru -WindowStyle Hidden `
    -RedirectStandardOutput $outLog -RedirectStandardError $errLog
$proc.Id | Set-Content $pidPath -Encoding ascii

$deadline = (Get-Date).AddSeconds($ReadyTimeoutSeconds)
$ready = $false
$lastVram = 0
while ((Get-Date) -lt $deadline) {
    if ($proc.HasExited) { break }
    Start-Sleep -Seconds 2
    try {
        $health = Invoke-WebRequest "http://127.0.0.1:$Port/health" -TimeoutSec 3 -UseBasicParsing
        if ($health.StatusCode -ne 200) { continue }
        $models = Invoke-RestMethod "http://127.0.0.1:$Port/v1/models" -TimeoutSec 3
        if (-not $models.data[0].id) { continue }
        $lastVram = [int](& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1)
        if ($lastVram -ge $MinVramMiB) { $ready = $true; break }
    } catch { }
}

if (-not $ready) {
    Write-Host "Muse Glimmer server did not become ready (pid $($proc.Id), exited=$($proc.HasExited), vram=${lastVram} MiB)." -ForegroundColor Red
    if (Test-Path $outLog) { Get-Content $outLog -Tail 20 | ForEach-Object { "out| $_" } }
    if (Test-Path $errLog) { Get-Content $errLog -Tail 40 | ForEach-Object { "err| $_" } }
    if (-not $proc.HasExited) { Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue }
    Remove-Item $pidPath -ErrorAction SilentlyContinue
    exit 1
}

Start-Sleep -Seconds 2
$m = (Invoke-RestMethod "http://127.0.0.1:$Port/v1/models" -TimeoutSec 5).data[0]
$used = [int](& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1)
Write-Host ("READY pid={0} model={1} vram_used={2} MiB url=http://127.0.0.1:{3}/ config={4}" -f $proc.Id, $m.id, $used, $Port, $cfgPath) -ForegroundColor Green

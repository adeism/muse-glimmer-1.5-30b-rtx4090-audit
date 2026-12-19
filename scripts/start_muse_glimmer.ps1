# start_muse_glimmer.ps1 - start Muse Glimmer 1.5 30B (llama.cpp b13510 CUDA)
# for the local audit. Dry run by default; pass -Run to start. Refuses a
# busy port and waits for /health, /v1/models and the VRAM threshold.
param(
    [ValidateSet('Q4_K_XL', 'Q5_K_XL')]
    [string]$Quant = 'Q4_K_XL',
    [int]$Port = 0,
    [string]$BindHost = '',
    [string]$LlamaDir = '',
    [string]$ModelsDir = '',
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
    [ValidateSet('', 'chat-fast', 'coding-fast', 'quality-q5', 'long-context-q4', 'long-context-q5', 'q5-dflash-experimental')]
    [string]$Preset = '',
    [switch]$ListPresets,
    [int]$ReadyTimeoutSeconds = 900,
    [int]$MinVramMiB = 15000,
    [switch]$Run
)

$ErrorActionPreference = 'Stop'

$presets = [ordered]@{
    'chat-fast' = [ordered]@{
        quant = 'Q4_K_XL'; context = 32768; dflash = $false; noMmapProjOffload = $false
        label = 'muse-chat-q4-32k'
        use_case = 'Quick chat / Q&A / summaries; full headroom, fastest reliable startup'
        opencode = 'strata-muse/muse-q4kxl-32k'
        expected = '~53.5 tok/s decode; ~6.2 GiB VRAM free; 32K context'
    }
    'coding-fast' = [ordered]@{
        quant = 'Q4_K_XL'; context = 32768; dflash = $true; noMmapProjOffload = $false
        label = 'muse-coding-q4-32k-dflash'
        use_case = 'Coding agent / tool calls / vision-fast; DFlash-2 accelerates decode'
        opencode = 'strata-muse/muse-q4kxl-32k'
        expected = '~97 tok/s decode (256-token mean); ~3.8 GiB VRAM free; 32K context'
    }
    'quality-q5' = [ordered]@{
        quant = 'Q5_K_XL'; context = 32768; dflash = $false; noMmapProjOffload = $false
        label = 'muse-quality-q5-32k'
        use_case = 'Quality-leaning short text/vision task (upstream lower KLD); single slot'
        opencode = 'strata-muse/muse-q5kxl-32k'
        expected = '~41 tok/s decode; ~0.9 GiB VRAM free; 32K context'
    }
    'long-context-q4' = [ordered]@{
        quant = 'Q4_K_XL'; context = 262144; dflash = $false; noMmapProjOffload = $false
        label = 'muse-long-q4-262k'
        use_case = 'Long-context code/logs/retrieval on Q4 (tested to 180k-token prefill)'
        opencode = 'strata-muse/muse-q4kxl-262k'
        expected = '~53.6 tok/s decode; ~4.3 GiB VRAM free; 262K context'
    }
    'long-context-q5' = [ordered]@{
        quant = 'Q5_K_XL'; context = 131072; dflash = $false; noMmapProjOffload = $true
        label = 'muse-long-q5-131k-cpummproj'
        use_case = 'Long-context Q5 text-only (CPU mmproj avoids VRAM-pressure prefill collapse)'
        opencode = 'strata-muse/muse-q5kxl-131k'
        expected = '~2.8k tok/s prefill on long prompts; CPU vision slow (~19.6 s/image); 131K context'
    }
    'q5-dflash-experimental' = [ordered]@{
        quant = 'Q5_K_XL'; context = 32768; dflash = $true; noMmapProjOffload = $true
        label = 'muse-q5-32k-dflash-cpummproj'
        use_case = 'Experimental max-speed Q5 (CPU mmproj required; tight VRAM)'
        opencode = 'strata-muse/muse-q5kxl-32k'
        expected = '~82 tok/s decode (256-token mean); ~0.54 GiB VRAM free; CPU vision ~20 s/image'
    }
}

if ($ListPresets) {
    foreach ($k in $presets.Keys) {
        $p = $presets[$k]
        Write-Host ("{0,-22} quant={1} ctx={2} dflash={3} cpu_mmproj={4} label={5}" -f $k, $p.quant, $p.context, $p.dflash, $p.noMmapProjOffload, $p.label)
        Write-Host ("  use case : {0}" -f $p.use_case)
        Write-Host ("  opencode : {0} | expected: {1}" -f $p.opencode, $p.expected)
    }
    exit 0
}

$presetNote = $null
if ($Preset) {
    $presetNote = $presets[$Preset]
    if ($PSBoundParameters.ContainsKey('Quant') -and $Quant -ne $presetNote.quant) {
        throw "Preset '$Preset' uses Quant=$($presetNote.quant); do not pass a conflicting -Quant."
    }
    if ($PSBoundParameters.ContainsKey('Context') -and $Context -ne $presetNote.context) {
        throw "Preset '$Preset' uses Context=$($presetNote.context); do not pass a conflicting -Context."
    }
    if ($PSBoundParameters.ContainsKey('Dflash') -and [bool]$Dflash -ne [bool]$presetNote.dflash) {
        throw "Preset '$Preset' sets Dflash=$($presetNote.dflash); do not pass a conflicting -Dflash."
    }
    if ($PSBoundParameters.ContainsKey('NoMmapProjOffload') -and [bool]$NoMmapProjOffload -ne [bool]$presetNote.noMmapProjOffload) {
        throw "Preset '$Preset' sets NoMmapProjOffload=$($presetNote.noMmapProjOffload); do not pass a conflicting -NoMmapProjOffload."
    }
    if ($PSBoundParameters.ContainsKey('Label') -and $Label -ne $presetNote.label) {
        throw "Preset '$Preset' uses Label=$($presetNote.label); do not pass a conflicting -Label."
    }
    $Quant = $presetNote.quant
    $Context = [int]$presetNote.context
    $Dflash = [bool]$presetNote.dflash
    $NoMmapProjOffload = [bool]$presetNote.noMmapProjOffload
    $Label = $presetNote.label
}

# --- Portable config resolution: CLI > env > scripts/config.local.json > error ---
$configPath = Join-Path $PSScriptRoot 'config.local.json'
$localCfg = $null
if (Test-Path $configPath) {
    try {
        $localCfg = Get-Content -Path $configPath -Raw -Encoding UTF8 | ConvertFrom-Json
    } catch {
        throw "Invalid JSON in $configPath : $($_.Exception.Message)"
    }
}

function Get-LocalConfigValue {
    param($Config, [string]$Key)
    if ($null -eq $Config) { return $null }
    $prop = $Config.PSObject.Properties[$Key]
    if ($null -eq $prop) { return $null }
    return $prop.Value
}

function Resolve-ConfigString {
    param(
        [bool]$HasCli,
        [string]$CliValue,
        [string]$EnvName,
        [string]$ConfigKey,
        [string]$FallbackKey,
        [string]$ExampleKey,
        [string]$ParamName,
        [string]$DefaultValue = ''
    )
    if ($HasCli -and -not [string]::IsNullOrWhiteSpace($CliValue)) { return $CliValue }
    if ($EnvName) {
        $envValue = [Environment]::GetEnvironmentVariable($EnvName)
        if (-not [string]::IsNullOrWhiteSpace($envValue)) { return $envValue }
    }
    $cfgValue = Get-LocalConfigValue -Config $localCfg -Key $ConfigKey
    if ($null -ne $cfgValue -and -not [string]::IsNullOrWhiteSpace([string]$cfgValue)) { return [string]$cfgValue }
    if ($FallbackKey) {
        $fallback = Get-LocalConfigValue -Config $localCfg -Key $FallbackKey
        if ($null -ne $fallback -and -not [string]::IsNullOrWhiteSpace([string]$fallback)) {
            return (Split-Path -Parent ([string]$fallback))
        }
    }
    if (-not [string]::IsNullOrWhiteSpace($DefaultValue)) { return $DefaultValue }
    $how = "Copy scripts/config.example.json to scripts/config.local.json and set '$ExampleKey'"
    if ($EnvName) { $how += ", or set environment variable $EnvName" }
    $how += ", or pass -$ParamName"
    throw "Missing $ParamName. $how (config path checked: $configPath)."
}

$LlamaDir = Resolve-ConfigString -HasCli ($PSBoundParameters.ContainsKey('LlamaDir')) -CliValue $LlamaDir `
    -EnvName 'LLAMA_BIN_DIR' -ConfigKey 'llama_bin_dir' -FallbackKey 'llama_server_bin' `
    -ExampleKey 'llama_bin_dir (or llama_server_bin)' -ParamName 'LlamaDir'
$ModelsDir = Resolve-ConfigString -HasCli ($PSBoundParameters.ContainsKey('ModelsDir')) -CliValue $ModelsDir `
    -EnvName 'MUSE_MODELS_DIR' -ConfigKey 'models_dir' -ExampleKey 'models_dir' -ParamName 'ModelsDir'
$resolvedHost = Resolve-ConfigString -HasCli ($PSBoundParameters.ContainsKey('BindHost')) -CliValue $BindHost `
    -EnvName 'MUSE_HOST' -ConfigKey 'default_host' -ExampleKey 'default_host' -ParamName 'BindHost' `
    -DefaultValue '127.0.0.1'
$resolvedPortText = Resolve-ConfigString -HasCli ($PSBoundParameters.ContainsKey('Port')) -CliValue $(if ($Port -gt 0) { [string]$Port } else { '' }) `
    -EnvName 'MUSE_PORT' -ConfigKey 'default_port' -ExampleKey 'default_port' -ParamName 'Port' `
    -DefaultValue '18097'
$Port = [int]$resolvedPortText
if ($Port -lt 1 -or $Port -gt 65535) { throw "Invalid Port '$resolvedPortText'." }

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
    '--host', $resolvedHost,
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
    host = $resolvedHost
    engine_label = "llama.cpp-b13510-Muse-Glimmer-1.5-30B-$Quant"
    preset = if ($Preset) { $Preset } else { $null }
    preset_use_case = if ($presetNote) { $presetNote.use_case } else { $null }
    opencode_option = if ($presetNote) { $presetNote.opencode } else { $null }
    expected = if ($presetNote) { $presetNote.expected } else { $null }
    started_at = (Get-Date).ToString('s')
}
$launch | ConvertTo-Json -Depth 6 | Set-Content $cfgPath -Encoding utf8

Write-Host 'Muse Glimmer 1.5 30B local audit server' -ForegroundColor Cyan
if ($presetNote) {
    Write-Host "  preset    : $Preset - $($presetNote.use_case)" -ForegroundColor Cyan
    Write-Host "  opencode  : $($presetNote.opencode) | expected: $($presetNote.expected)"
}
Write-Host "  quant     : $Quant ($model)"
Write-Host "  alias     : $alias"
Write-Host "  url       : http://$resolvedHost`:$Port/v1"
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
        $health = Invoke-WebRequest "http://$resolvedHost`:$Port/health" -TimeoutSec 3 -UseBasicParsing
        if ($health.StatusCode -ne 200) { continue }
        $models = Invoke-RestMethod "http://$resolvedHost`:$Port/v1/models" -TimeoutSec 3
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
$m = (Invoke-RestMethod "http://$resolvedHost`:$Port/v1/models" -TimeoutSec 5).data[0]
$used = [int](& nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | Select-Object -First 1)
Write-Host ("READY pid={0} model={1} vram_used={2} MiB url=http://{3}:{4}/ config={5}" -f $proc.Id, $m.id, $used, $resolvedHost, $Port, $cfgPath) -ForegroundColor Green
exit 0

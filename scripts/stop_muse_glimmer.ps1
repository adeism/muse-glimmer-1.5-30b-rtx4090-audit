# stop_muse_glimmer.ps1 - stop the Muse Glimmer llama-server started by
# start_muse_glimmer.ps1. Verifies the PID file and command line before
# stopping; waits for the port to clear and VRAM to return to idle.
param(
    [string]$Label = 'muse-glimmer-q4_k_xl-ctx32768',
    [int]$Port = 0,
    [int]$IdleMaxMiB = 3000,
    [int]$WaitSeconds = 90,
    [string]$LogsDir = '',
    [string]$LlamaDir = ''
)

$ErrorActionPreference = 'Stop'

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
$resolvedPortText = Resolve-ConfigString -HasCli ($PSBoundParameters.ContainsKey('Port')) -CliValue $(if ($Port -gt 0) { [string]$Port } else { '' }) `
    -EnvName 'MUSE_PORT' -ConfigKey 'default_port' -ExampleKey 'default_port' -ParamName 'Port' `
    -DefaultValue '18097'
$Port = [int]$resolvedPortText
if ($Port -lt 1 -or $Port -gt 65535) { throw "Invalid Port '$resolvedPortText'." }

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
exit 0

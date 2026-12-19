# 启动配置里的 CDP 浏览器（ego / chrome），已在运行则直接复用。
# 用法: powershell -ExecutionPolicy Bypass -File start-browser.ps1 -Backend ego
param(
    [Parameter(Mandatory = $true)][string]$Backend,
    [string]$Config
)
if (-not $Config) { $Config = Join-Path (Split-Path -Parent $MyInvocation.MyCommand.Path) "..\config\browsers.json" }

$cfg = Get-Content $Config -Raw -Encoding UTF8 | ConvertFrom-Json
$b = $cfg.backends.$Backend
if ($null -eq $b) { Write-Error "配置里没有浏览器: $Backend"; exit 2 }
if ($b.type -ne "cdp") { Write-Output "BACKEND=$Backend 类型为 $($b.type)，不需要用本脚本启动，请按 SKILL.md 中对应方式接入"; exit 0 }
if (-not (Test-Path $b.exe)) { Write-Error "找不到浏览器程序: $($b.exe)"; exit 3 }

$url = "http://127.0.0.1:$($b.port)/json/version"
function Test-Cdp { try { (Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 2).Content -match "webSocketDebuggerUrl" } catch { $false } }

if (-not (Test-Cdp)) {
    New-Item -ItemType Directory -Force $b.profile_dir | Out-Null
    Start-Process $b.exe -ArgumentList "--remote-debugging-port=$($b.port)", "--user-data-dir=$($b.profile_dir)", "--no-first-run", "--no-default-browser-check" | Out-Null
    for ($i = 0; $i -lt 30; $i++) { Start-Sleep -Milliseconds 500; if (Test-Cdp) { break } }
}

if (Test-Cdp) {
    Write-Output "CDP_READY=http://127.0.0.1:$($b.port)"
    exit 0
}
Write-Error "浏览器已启动但 CDP 端口 $($b.port) 不可用。请关闭所有该浏览器窗口后重试。"
exit 4

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$logDir = Join-Path $root "automation\logs"
foreach ($name in @("smartlab-web-local.pid", "smartlab-api-local.pid")) {
    $file = Join-Path $logDir $name
    if (-not (Test-Path -LiteralPath $file)) { continue }
    $processId = 0
    if ([int]::TryParse((Get-Content -LiteralPath $file -Raw).Trim(), [ref]$processId)) {
        $process = Get-Process -Id $processId -ErrorAction SilentlyContinue
        if ($process -and $process.ProcessName -eq "python") {
            Stop-Process -Id $processId -ErrorAction SilentlyContinue
        }
    }
    Remove-Item -LiteralPath $file -Force
}
Write-Output "Stopped SmartLab processes launched by run_smartlab.ps1."

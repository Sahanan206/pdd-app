$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root ".venv\Scripts\python.exe"
$logDir = Join-Path $root "automation\logs"
$secretFile = Join-Path $root "web\.streamlit\secrets.toml"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Project Python environment is missing. Create .venv with Python 3.11 and install web/requirements.txt first."
}
if (-not (Test-Path -LiteralPath $secretFile)) {
    throw "Supabase config is missing. Copy web/.streamlit/secrets.toml.example to web/.streamlit/secrets.toml and add your project anon key."
}
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
$env:SMARTLAB_API_URL = "http://127.0.0.1:8001"
$env:SMARTLAB_AUTH_DISABLED = "false"

function Test-Endpoint([string] $Url) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch {
        return $false
    }
}

$apiHealth = "http://127.0.0.1:8001/health"
if (-not (Test-Endpoint $apiHealth)) {
    foreach ($log in @("smartlab-api-local.log", "smartlab-api-local.err.log")) {
        Remove-Item -LiteralPath (Join-Path $logDir $log) -Force -ErrorAction SilentlyContinue
    }
    $api = Start-Process -FilePath $python -ArgumentList @(
        "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1", "--port", "8001"
    ) -WorkingDirectory $root -RedirectStandardOutput (Join-Path $logDir "smartlab-api-local.log") `
      -RedirectStandardError (Join-Path $logDir "smartlab-api-local.err.log") -WindowStyle Hidden -PassThru
    Set-Content -LiteralPath (Join-Path $logDir "smartlab-api-local.pid") -Value $api.Id
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        if (Test-Endpoint $apiHealth) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw "SmartLab API did not start. Check automation/logs/smartlab-api-local.err.log." }
}

$webHealth = "http://127.0.0.1:8502/_stcore/health"
if (-not (Test-Endpoint $webHealth)) {
    foreach ($log in @("smartlab-web-local.log", "smartlab-web-local.err.log")) {
        Remove-Item -LiteralPath (Join-Path $logDir $log) -Force -ErrorAction SilentlyContinue
    }
    $web = Start-Process -FilePath $python -ArgumentList @(
        "-m", "streamlit", "run", "web/app.py", "--server.address", "0.0.0.0",
        "--server.port", "8502", "--server.headless", "true", "--browser.gatherUsageStats", "false"
    ) -WorkingDirectory $root -RedirectStandardOutput (Join-Path $logDir "smartlab-web-local.log") `
      -RedirectStandardError (Join-Path $logDir "smartlab-web-local.err.log") -WindowStyle Hidden -PassThru
    Set-Content -LiteralPath (Join-Path $logDir "smartlab-web-local.pid") -Value $web.Id
    $ready = $false
    for ($i = 0; $i -lt 40; $i++) {
        if (Test-Endpoint $webHealth) { $ready = $true; break }
        Start-Sleep -Seconds 1
    }
    if (-not $ready) { throw "SmartLab web app did not start. Check automation/logs/smartlab-web-local.err.log." }
}

Write-Output "SmartLab web app is ready at http://localhost:8502"
Write-Output "SmartLab API health is at http://127.0.0.1:8001/health"

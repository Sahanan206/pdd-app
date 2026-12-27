$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$python = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path -LiteralPath $python)) {
    $python = "C:\Users\SAHANA N\AppData\Local\Programs\Python\Python311\python.exe"
}
if (-not (Test-Path -LiteralPath $python)) {
    throw "Python 3.11+ environment not found. Create .venv and install web/requirements.txt first."
}

$logDir = Join-Path $root "automation\logs"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null

# SmartLab runs standalone on port 8502 only (no port 8000, 8001, or 8501 required).
$env:SMARTLAB_API_URL = ""
$env:SMARTLAB_AUTH_DISABLED = "false"

function Test-Endpoint([string] $Url) {
    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri $Url -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch {
        return $false
    }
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
    if (-not $ready) { throw "SmartLab web app did not start on port 8502. Check automation/logs/smartlab-web-local.err.log." }
}

Write-Output "SmartLab web app is ready at http://localhost:8502 (only port 8502 is opened)."

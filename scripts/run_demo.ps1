# Start the API (uvicorn :8000) and the demo UI (streamlit :8501) with uv; no Docker.
#
#   uv sync --group demo
#   powershell -ExecutionPolicy Bypass -File scripts/run_demo.ps1
#
# Needs data/ (dev contracts, parses, embedding cache, register) and OPENAI_API_KEY in .env.
# The API loads its indexes at start-up; the UI starts once /health reports ok.
# Stop with Ctrl+C (the API process is stopped too).

$ErrorActionPreference = "Stop"
Set-Location (Split-Path -Parent $PSScriptRoot)

$api = Start-Process -FilePath uv -ArgumentList "run", "uvicorn", "contract_intel.api.app:app", "--port", "8000" -PassThru -NoNewWindow
try {
    Write-Host "Waiting for the API to load its indexes (up to 5 minutes)..."
    $ok = $false
    for ($i = 0; $i -lt 150; $i++) {
        try {
            $h = Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 3
            if ($h.status -eq "ok") { $ok = $true; break }
            if ($h.status -eq "degraded") { throw "API started degraded: $($h.error)" }
        } catch [System.Net.WebException] { }
        Start-Sleep -Seconds 2
    }
    if (-not $ok) { throw "API did not become healthy" }
    Write-Host "API ready: http://localhost:8000/docs   Demo: http://localhost:8501"
    uv run --group demo streamlit run frontend/app.py --server.port 8501 --server.headless true --server.address localhost
}
finally {
    if (-not $api.HasExited) { Stop-Process -Id $api.Id -Force }
}

param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$MonitorArgs
)

Set-Location $PSScriptRoot

if (-not (Test-Path ".env")) {
    Write-Host "Hinweis: Es wurde noch keine .env gefunden." -ForegroundColor Yellow
    Write-Host "Bitte kopiere zuerst .env.example nach .env und trage deine DISCORD_WEBHOOK_URL ein." -ForegroundColor Yellow
    Write-Host "Beispiel: Copy-Item .env.example .env" -ForegroundColor Cyan
    Write-Host "Starte vorerst im Trockenlauf (--once --dry-run)..." -ForegroundColor Cyan
    py -3.12 -m ps5_monitor --once --dry-run
    exit $LASTEXITCODE
}

py -3.12 -m ps5_monitor @MonitorArgs
exit $LASTEXITCODE

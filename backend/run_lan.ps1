# Starts the BLUE-MONEY API on the local network so that phones and other
# computers can use it. Run from this folder:
#   powershell -ExecutionPolicy Bypass -File .\run_lan.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$python = Join-Path (Split-Path $PSScriptRoot -Parent) "venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

if (-not (Test-Path (Join-Path $PSScriptRoot ".env"))) {
    $bytes = New-Object byte[] 32
    [System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $secret = [Convert]::ToBase64String($bytes)
    @"
SECRET_KEY=$secret
AUTH_TOKEN_MAX_AGE=604800
CORS_ORIGINS=
SESSION_COOKIE_SAMESITE=Lax
SESSION_COOKIE_SECURE=false
"@ | Set-Content -Path (Join-Path $PSScriptRoot ".env") -Encoding ASCII
    Write-Host "Fichier .env cree avec une cle secrete aleatoire." -ForegroundColor Yellow
}

$port = if ($env:PORT) { $env:PORT } else { "5000" }

$ip = Get-NetIPConfiguration |
    Where-Object { $_.NetAdapter.Status -eq "Up" -and $_.IPv4DefaultGateway -ne $null } |
    ForEach-Object { $_.IPv4Address.IPAddress } |
    Select-Object -First 1

Write-Host "Preparation de la base de donnees..." -ForegroundColor Cyan
& $python -m flask --app "app:create_app" db upgrade
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
& $python -m flask --app "app:create_app" seed-db --demo
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host ""
Write-Host "BLUE-MONEY accessible sur le reseau local :" -ForegroundColor Cyan
if ($ip) {
    Write-Host "  http://$ip`:$port/login" -ForegroundColor Green
} else {
    Write-Host "  http://<IP-de-cette-machine>:$port/login"
    Write-Host "  (aucune adresse IP locale detectee)"
}
Write-Host ""
Write-Host "Si un autre appareil ne peut pas se connecter, ouvrez le port en administrateur :"
Write-Host "  New-NetFirewallRule -DisplayName 'BLUE-MONEY $port' -Direction Inbound -Protocol TCP -LocalPort $port -Action Allow"
Write-Host ""
Write-Host "Arret du serveur : Ctrl+C"
Write-Host ""

& $python -m flask --app "app:create_app" run --host 0.0.0.0 --port $port

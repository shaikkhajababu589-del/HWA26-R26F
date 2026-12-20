# WorkConnect Android APK Builder (Flet / Python Flutter)
# Usage:
#   .\build_apk.ps1
#   .\build_apk.ps1 -ApiUrl "https://your-backend.onrender.com/api"

param(
    [string]$ApiUrl = ""
)

$ErrorActionPreference = "Stop"

Write-Host "=== WorkConnect APK Build ===" -ForegroundColor Cyan

if ($ApiUrl) {
    $cfgPath = Join-Path $PSScriptRoot "flet_ui\mobile_config.json"
    @{ apiUrl = $ApiUrl.TrimEnd("/") } | ConvertTo-Json | Set-Content -Path $cfgPath -Encoding UTF8
    Write-Host "Configured mobile API URL -> $ApiUrl" -ForegroundColor Green
}

Write-Host "Ensuring flet and httpx are installed..." -ForegroundColor Yellow
python -m pip install --upgrade flet httpx

Write-Host "Building Android APK (this can take several minutes on first run)..." -ForegroundColor Yellow
flet build apk --module-name flet_app --project workconnect --org com.workconnect

$apkPath = Join-Path $PSScriptRoot "build\apk\app-release.apk"
if (Test-Path $apkPath) {
    Write-Host "`nAPK built successfully!" -ForegroundColor Green
    Write-Host "File: $apkPath" -ForegroundColor Green
    Write-Host "Copy this APK to your Android phone and install it." -ForegroundColor Cyan
} else {
    Write-Host "`nBuild finished. Check the build\apk\ folder for your .apk file." -ForegroundColor Yellow
}

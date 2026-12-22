param(
    [string]$InstallRoot = "$env:LOCALAPPDATA\Programs\FFT IN DSP",
    [string]$DesktopDir = [Environment]::GetFolderPath("Desktop"),
    [string]$StartMenuProgramsDir = (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs")
)

$ErrorActionPreference = "Stop"

$desktopShortcutPath = Join-Path $DesktopDir "FFT IN DSP.lnk"
$menuShortcutPath = Join-Path $StartMenuProgramsDir "FFT IN DSP.lnk"
$menuUninstallPath = Join-Path $StartMenuProgramsDir "Uninstall FFT IN DSP.lnk"

foreach ($path in @($desktopShortcutPath, $menuShortcutPath, $menuUninstallPath)) {
    if (Test-Path -LiteralPath $path) {
        Remove-Item -LiteralPath $path -Force
    }
}

if (Test-Path -LiteralPath $InstallRoot) {
    $cleanupScript = Join-Path $env:TEMP ("fft_in_dsp_cleanup_{0}.cmd" -f [guid]::NewGuid().ToString("N"))
    @"
@echo off
ping 127.0.0.1 -n 3 > nul
rmdir /s /q "$InstallRoot"
del "%~f0"
"@ | Set-Content -LiteralPath $cleanupScript -Encoding ASCII

    Start-Process -WindowStyle Hidden -FilePath "cmd.exe" -ArgumentList "/c `"$cleanupScript`""
}

Write-Host ""
Write-Host "FFT IN DSP uninstall scheduled." -ForegroundColor Yellow
Write-Host "Removed shortcuts and queued deletion for: $InstallRoot"

param(
    [string]$InstallRoot = "$env:LOCALAPPDATA\Programs\FFT IN DSP",
    [string]$DesktopDir = [Environment]::GetFolderPath("Desktop"),
    [string]$StartMenuProgramsDir = (Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs")
)

$ErrorActionPreference = "Stop"

$packageRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$sourceExe = Join-Path $packageRoot "FFT IN DSP.exe"
$sourceUninstallPs1 = Join-Path $packageRoot "Uninstall-FFT-IN-DSP.ps1"
$sourceUninstallBat = Join-Path $packageRoot "Uninstall FFT IN DSP.bat"

if (-not (Test-Path -LiteralPath $sourceExe)) {
    throw "Missing application file: $sourceExe"
}

New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
New-Item -ItemType Directory -Force -Path $DesktopDir | Out-Null
New-Item -ItemType Directory -Force -Path $StartMenuProgramsDir | Out-Null

$targetExe = Join-Path $InstallRoot "FFT IN DSP.exe"
$targetUninstallPs1 = Join-Path $InstallRoot "Uninstall-FFT-IN-DSP.ps1"
$targetUninstallBat = Join-Path $InstallRoot "Uninstall FFT IN DSP.bat"

Copy-Item -LiteralPath $sourceExe -Destination $targetExe -Force

if (Test-Path -LiteralPath $sourceUninstallPs1) {
    Copy-Item -LiteralPath $sourceUninstallPs1 -Destination $targetUninstallPs1 -Force
}

if (Test-Path -LiteralPath $sourceUninstallBat) {
    Copy-Item -LiteralPath $sourceUninstallBat -Destination $targetUninstallBat -Force
}

$wsh = New-Object -ComObject WScript.Shell

$desktopShortcutPath = Join-Path $DesktopDir "FFT IN DSP.lnk"
$desktopShortcut = $wsh.CreateShortcut($desktopShortcutPath)
$desktopShortcut.TargetPath = $targetExe
$desktopShortcut.WorkingDirectory = $InstallRoot
$desktopShortcut.Description = "FFT IN DSP"
$desktopShortcut.Save()

$menuShortcutPath = Join-Path $StartMenuProgramsDir "FFT IN DSP.lnk"
$menuShortcut = $wsh.CreateShortcut($menuShortcutPath)
$menuShortcut.TargetPath = $targetExe
$menuShortcut.WorkingDirectory = $InstallRoot
$menuShortcut.Description = "FFT IN DSP"
$menuShortcut.Save()

if (Test-Path -LiteralPath $targetUninstallBat) {
    $menuUninstallPath = Join-Path $StartMenuProgramsDir "Uninstall FFT IN DSP.lnk"
    $menuUninstall = $wsh.CreateShortcut($menuUninstallPath)
    $menuUninstall.TargetPath = $targetUninstallBat
    $menuUninstall.WorkingDirectory = $InstallRoot
    $menuUninstall.Description = "Uninstall FFT IN DSP"
    $menuUninstall.Save()
}

Write-Host ""
Write-Host "FFT IN DSP installed successfully." -ForegroundColor Green
Write-Host "Install path: $InstallRoot"
Write-Host "Desktop shortcut: $desktopShortcutPath"
Write-Host "Start menu shortcut: $menuShortcutPath"


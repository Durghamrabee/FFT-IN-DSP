@echo off
setlocal
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0Uninstall-FFT-IN-DSP.ps1"
if errorlevel 1 (
    echo.
    echo Uninstall failed.
    pause
    exit /b 1
)
echo.
echo Uninstall completed.
pause
endlocal


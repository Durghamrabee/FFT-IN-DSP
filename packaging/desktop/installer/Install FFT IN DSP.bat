@echo off
setlocal
cd /d "%~dp0"
powershell -ExecutionPolicy Bypass -File "%~dp0Install-FFT-IN-DSP.ps1"
if errorlevel 1 (
    echo.
    echo Installation failed.
    pause
    exit /b 1
)
echo.
echo Installation completed.
pause
endlocal


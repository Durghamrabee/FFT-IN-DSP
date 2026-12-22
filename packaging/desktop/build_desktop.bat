@echo off
setlocal
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..\..") do set "PROJECT_ROOT=%%~fI"
cd /d "%PROJECT_ROOT%"

echo Building FFT Butterfly Desktop application...
python -m PyInstaller --noconfirm --clean "%SCRIPT_DIR%FFTButterflyDesktop.spec" --distpath "%PROJECT_ROOT%\dist" --workpath "%PROJECT_ROOT%\build"

if errorlevel 1 (
    echo.
    echo Build failed.
    exit /b 1
)

echo.
echo Build completed successfully.
echo Output file: %PROJECT_ROOT%\dist\FFT IN DSP.exe
endlocal

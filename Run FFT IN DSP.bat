@echo off
setlocal

set "PROJECT_DIR=%~dp0"
set "APP_SCRIPT=%PROJECT_DIR%src\sv_code_fft_butterrfly_app.py"

cd /d "%PROJECT_DIR%"

if not exist "%APP_SCRIPT%" (
    echo Could not find the application file:
    echo %APP_SCRIPT%
    echo.
    pause
    exit /b 1
)

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 "%APP_SCRIPT%"
    goto done
)

where python >nul 2>nul
if %errorlevel%==0 (
    python "%APP_SCRIPT%"
    goto done
)

echo Python was not found.
echo Install Python or run the packaged app from dist\FFT IN DSP.exe.
echo.
pause
exit /b 1

:done
if errorlevel 1 (
    echo.
    echo The app closed with an error.
    pause
)

endlocal

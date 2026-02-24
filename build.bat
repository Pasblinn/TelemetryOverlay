@echo off
echo ═══════════════════════════════════════════
echo   Telemetry Overlay - Build
echo ═══════════════════════════════════════════

echo.
echo [1/3] Installing dependencies...
pip install pyinstaller pygame PyQt5

echo.
echo [2/3] Building executable...
python -m PyInstaller --onefile --noconsole --name "TelemetryOverlay" overlay.py
if not exist "dist\TelemetryOverlay.exe" (
    echo ERROR: Build failed. Check errors above.
    pause
    exit /b 1
)
echo      OK: dist\TelemetryOverlay.exe

echo.
echo [3/3] Building installer with NSIS...
where makensis >nul 2>&1
if %errorlevel% neq 0 (
    echo NSIS not found in PATH.
    echo Trying default install location...
    if exist "C:\Program Files (x86)\NSIS\makensis.exe" (
        "C:\Program Files (x86)\NSIS\makensis.exe" installer.nsi
    ) else if exist "C:\Program Files\NSIS\makensis.exe" (
        "C:\Program Files\NSIS\makensis.exe" installer.nsi
    ) else (
        echo.
        echo NSIS not installed. Download from: https://nsis.sourceforge.io/Download
        echo After installing NSIS, run this script again.
        echo.
        echo The standalone .exe is still available at: dist\TelemetryOverlay.exe
        pause
        exit /b 0
    )
) else (
    makensis installer.nsi
)

if exist "TelemetryOverlay_Setup.exe" (
    echo.
    echo ═══════════════════════════════════════════
    echo   BUILD COMPLETE
    echo   Installer: TelemetryOverlay_Setup.exe
    echo ═══════════════════════════════════════════
) else (
    echo ERROR: NSIS build failed.
)

pause

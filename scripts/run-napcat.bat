@echo off
setlocal
REM Foreground launcher (debug / first-time QR login)
cd /d "%~dp0..\tools\napcat\app"
if not exist "%~dp0..\tools\napcat\tmp" mkdir "%~dp0..\tools\napcat\tmp"
set "TEMP=%~dp0..\tools\napcat\tmp"
set "TMP=%~dp0..\tools\napcat\tmp"
set "TMPDIR=%~dp0..\tools\napcat\tmp"
chcp 65001 >nul
echo ==== start %DATE% %TIME% ====
"%~dp0..\tools\napcat\app\node.exe" index.js -q %1
echo.
echo ==== ended ====
pause
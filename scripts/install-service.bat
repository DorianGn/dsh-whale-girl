@echo off
setlocal
REM ============================================================
REM  Install NapCat as a Windows service (run as Administrator)
REM  Edit the four paths below before running.
REM ============================================================
set "NSSM=C:\tools\nssm\nssm.exe"
set "APPDIR=%~dp0..\tools\napcat\app"
set "ROOT=%~dp0..\tools\napcat"
set "LOGDIR=%~dp0..\logs"
set "SVC=NapCatQQ"
set "UIN=YOUR_QQ_NUMBER"

net session >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Right-click this file and choose: Run as administrator
  pause
  exit /b 1
)
if not exist "%NSSM%" ( echo [ERROR] nssm.exe not found: %NSSM% & pause & exit /b 1 )
if not exist "%APPDIR%\node.exe" ( echo [ERROR] node.exe not found in %APPDIR% & pause & exit /b 1 )

if not exist "%LOGDIR%" mkdir "%LOGDIR%"
if not exist "%ROOT%\tmp" mkdir "%ROOT%\tmp"

echo [1/6] Stopping running NapCat...
powershell -NoProfile -Command "Get-Process node -ErrorAction SilentlyContinue | Where-Object { $_.Path -like '*tools\napcat\app\*' } | ForEach-Object { Stop-Process -Id $_.Id -Force }"
timeout /t 2 >nul

echo [2/6] Removing old service if present...
"%NSSM%" stop %SVC% >nul 2>&1
"%NSSM%" remove %SVC% confirm >nul 2>&1

echo [3/6] Installing service %SVC% ...
"%NSSM%" install %SVC% "%APPDIR%\node.exe" "index.js -q %UIN%"
if errorlevel 1 ( echo [ERROR] nssm install failed & pause & exit /b 1 )

echo [4/6] Configuring...
"%NSSM%" set %SVC% AppDirectory "%APPDIR%" >nul
"%NSSM%" set %SVC% DisplayName "NapCat QQ Bot (OneBot)" >nul
"%NSSM%" set %SVC% Description "NapCat OneBot endpoint for dsh-im(6700) and drop-by(3001)" >nul
"%NSSM%" set %SVC% AppEnvironmentExtra "TEMP=%ROOT%\tmp" "TMP=%ROOT%\tmp" "TMPDIR=%ROOT%\tmp" >nul
"%NSSM%" set %SVC% AppStdout "%LOGDIR%\out.log" >nul
"%NSSM%" set %SVC% AppStderr "%LOGDIR%\err.log" >nul
"%NSSM%" set %SVC% AppRotateFiles 1 >nul
"%NSSM%" set %SVC% AppRotateBytes 10485760 >nul
"%NSSM%" set %SVC% AppStopMethodConsole 5000 >nul
"%NSSM%" set %SVC% AppRestartDelay 5000 >nul
"%NSSM%" set %SVC% Start SERVICE_AUTO_START >nul

echo [5/6] Account:
echo    ENTER      = LocalSystem (separate QQ data dir, requires one QR scan)
echo    Type 1     = current user (keeps existing login, needs Windows password)
set /p CHOICE=Choice: 
if "%CHOICE%"=="1" (
  "%NSSM%" set %SVC% ObjectName ".\%USERNAME%"
) else (
  "%NSSM%" set %SVC% ObjectName LocalSystem >nul
)

echo [6/6] Starting...
"%NSSM%" start %SVC%
timeout /t 5 >nul
"%NSSM%" status %SVC%
echo.
echo Done. WebUI: http://127.0.0.1:6099/webui
pause
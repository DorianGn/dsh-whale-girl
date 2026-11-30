@echo off
setlocal
set "NSSM=C:\tools\nssm\nssm.exe"
set "SVC=NapCatQQ"
net session >nul 2>&1
if errorlevel 1 ( echo [ERROR] Run as administrator & pause & exit /b 1 )
"%NSSM%" stop %SVC% >nul 2>&1
"%NSSM%" remove %SVC% confirm
echo Done. Config and data are kept.
pause
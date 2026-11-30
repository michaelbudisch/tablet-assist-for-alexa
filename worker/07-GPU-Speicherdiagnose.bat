@echo off
setlocal
cd /d "%~dp0"
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\windows\GPU-VRAM-Diagnose.ps1"
if errorlevel 1 echo FEHLER bei GPU-Diagnose. Pruefe Docker Desktop und NVIDIA-Treiber.
echo.
echo Bericht im Worker-Ordner: GPU-Speicherbericht.txt
pause

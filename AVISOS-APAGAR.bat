@echo off
cd /d "%~dp0claude-reloj"
type nul > apagado
del /q sesiones\* 2>nul
powershell -NoProfile -Command "Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }"
echo Avisos y chat del reloj APAGADOS. Para volver: AVISOS-ENCENDER.bat
pause

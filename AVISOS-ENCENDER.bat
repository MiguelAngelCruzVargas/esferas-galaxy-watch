@echo off
cd /d "%~dp0claude-reloj"
del /q apagado 2>nul
start "" pythonw servidor.py
echo Avisos y chat del reloj ENCENDIDOS.
pause

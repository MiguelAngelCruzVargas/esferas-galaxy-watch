@echo off
setlocal
title Quitar Reloj Claude
cd /d "%~dp0"
py -3 "%~dp0instalar.py" --quitar 2>nul || python "%~dp0instalar.py" --quitar
echo.
pause

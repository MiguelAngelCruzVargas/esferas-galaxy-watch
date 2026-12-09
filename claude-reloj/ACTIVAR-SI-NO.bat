@echo off
title Contestar permisos desde el reloj
echo Vas a permitir que el reloj conteste SI o NO a los permisos de Claude Code.
echo Para quitarlo despues: DESACTIVAR-SI-NO.bat
echo.
pause
python "%~dp0activar_permisos.py"
pause

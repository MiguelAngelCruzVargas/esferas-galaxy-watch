@echo off
setlocal
title Reloj Claude - Instalador
cd /d "%~dp0"
set "PY="
set "PYW="
py -3 -c "import sys" >nul 2>&1
if not errorlevel 1 (set "PY=py -3" & set "PYW=pyw -3")
if not defined PY (
  python -c "import sys" >nul 2>&1
  if not errorlevel 1 (set "PY=python" & set "PYW=pythonw")
)
if not defined PY goto sinpython
%PY% -c "import tkinter" >nul 2>&1
if errorlevel 1 goto sinventana
rem Con ventana: se abre el instalador grafico y esta consola se cierra sola.
start "" %PYW% "%~dp0instalar.py" %*
exit /b 0

:sinventana
echo No encontre la parte grafica de Python (tkinter); sigo en esta ventana.
%PY% "%~dp0instalar.py" --texto %*
goto fin

:sinpython
echo Falta Python 3. Se puede instalar con winget, el instalador oficial de Microsoft (Python.Python.3.12).
choice /m "Instalar Python ahora"
if errorlevel 2 goto fin
winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
echo.
echo Python quedo instalado. Cierra esta ventana y abre Instalar.cmd otra vez.

:fin
echo.
pause

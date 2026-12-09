@echo off
setlocal
title Instalar Reloj Claude
cd /d "%~dp0"
set PY=
py -3 -c "import sys" >nul 2>&1 && set PY=py -3
if not defined PY (python -c "import sys" >nul 2>&1 && set PY=python)
if not defined PY (
  echo Falta Python. Se puede instalar desde winget, el instalador oficial de Microsoft ^(Python.Python.3.12^).
  choice /m "Instalar Python ahora"
  if errorlevel 2 goto fin
  winget install -e --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements
  py -3 -c "import sys" >nul 2>&1 && set PY=py -3
  if not defined PY (
    echo Python quedo instalado. Cierra esta ventana y abre Instalar.cmd otra vez.
    goto fin
  )
)
%PY% "%~dp0instalar.py" %*
:fin
echo.
pause

#!/bin/sh
# Mac: doble clic. Si dice que "no se puede abrir": clic derecho > Abrir (una sola vez).
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then
  echo "Falta Python 3. Instalalo desde https://www.python.org/downloads/ y abre este archivo otra vez."
  printf "Pulsa Enter para cerrar... "; read -r _; exit 1
fi
if "$PY" -c "import tkinter" >/dev/null 2>&1; then
  exec "$PY" instalar.py "$@"
fi
echo "No encontre la parte grafica de Python (tkinter); sigo en esta terminal."
echo "(El Python de python.org la trae completa: https://www.python.org/downloads/)"
"$PY" instalar.py --texto "$@"
printf "\nPulsa Enter para cerrar... "; read -r _

#!/bin/sh
# Linux: ./instalar.sh   (o clic derecho > Ejecutar). Con --quitar lo desinstala.
cd "$(dirname "$0")" || exit 1
PY=$(command -v python3 || command -v python)
if [ -z "$PY" ]; then
  echo "Falta Python 3. En Debian/Ubuntu: sudo apt install python3 python3-tk"
  exit 1
fi
if [ -n "$DISPLAY$WAYLAND_DISPLAY" ] && "$PY" -c "import tkinter" >/dev/null 2>&1; then
  exec "$PY" instalar.py "$@"
fi
echo "Sin ventana (falta pantalla o tkinter); sigo en la terminal."
echo "Para la ventana grafica: sudo apt install python3-tk   (Fedora: sudo dnf install python3-tkinter)"
exec "$PY" instalar.py --texto "$@"

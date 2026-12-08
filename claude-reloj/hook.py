"""Hook de Claude Code: anota el estado de la sesion y enciende el servidor si hace falta.

Uso: python hook.py trabajando|esperando|listo|fin
No escribe nada en pantalla y nunca falla, para no estorbar a Claude Code.
"""
import json
import socket
import subprocess
import sys
from pathlib import Path


def encender_servidor(puerto):
    with socket.socket() as s:
        s.settimeout(0.2)
        if s.connect_ex(("127.0.0.1", puerto)) == 0:
            return
    python = Path(sys.executable).with_name("pythonw.exe")
    opciones = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    close_fds=True, cwd=str(Path(__file__).parent))
    suelto = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    orden = [str(python if python.exists() else sys.executable), str(Path(__file__).with_name("servidor.py"))]
    try:
        subprocess.Popen(orden, creationflags=suelto | subprocess.CREATE_BREAKAWAY_FROM_JOB, **opciones)
    except OSError:
        subprocess.Popen(orden, creationflags=suelto, **opciones)


def main():
    # AVISOS-APAGAR.bat crea este archivo
    if Path(__file__).with_name("apagado").exists():
        return
    from estado import PUERTO, guardar
    datos = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    guardar(datos.get("session_id", ""), sys.argv[1], Path(datos.get("cwd", "")).name)
    encender_servidor(PUERTO)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass

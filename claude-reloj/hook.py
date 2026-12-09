"""Hook de Claude Code: anota el estado de la sesion y enciende el servidor si hace falta.

Uso: python hook.py trabajando|esperando|listo|fin
No escribe nada en pantalla y nunca falla, para no estorbar a Claude Code.
"""
import json
import os
import re
import socket
import subprocess
import sys
from pathlib import Path


def encender_servidor(puerto):
    with socket.socket() as s:
        s.settimeout(0.2)
        if s.connect_ex(("127.0.0.1", puerto)) == 0:
            return
    opciones = dict(stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                    close_fds=True, cwd=str(Path(__file__).parent))
    if os.name != "nt":  # Mac y Linux: en su propia sesion, para que no muera con la terminal
        subprocess.Popen([sys.executable, str(Path(__file__).with_name("servidor.py"))],
                         start_new_session=True, **opciones)
        return
    python = Path(sys.executable).with_name("pythonw.exe")
    suelto = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    orden = [str(python if python.exists() else sys.executable), str(Path(__file__).with_name("servidor.py"))]
    try:
        subprocess.Popen(orden, creationflags=suelto | subprocess.CREATE_BREAKAWAY_FROM_JOB, **opciones)
    except OSError:
        subprocess.Popen(orden, creationflags=suelto, **opciones)


def corto(texto, largo=60):
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= largo else texto[:largo - 1] + "…"


def ultimo_mensaje(datos):
    """Lo ultimo que dijo Claude: viene en el hook o se saca del final de la conversacion."""
    texto = datos.get("last_assistant_message")
    if isinstance(texto, str) and texto.strip():
        return texto
    try:
        with open(datos["transcript_path"], "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 300_000))
            lineas = f.read().decode("utf-8", "replace").splitlines()
        for linea in reversed(lineas):
            try:
                d = json.loads(linea)
            except ValueError:
                continue
            if d.get("type") == "assistant":
                partes = [b.get("text", "") for b in d.get("message", {}).get("content", [])
                          if isinstance(b, dict) and b.get("type") == "text"]
                if any(p.strip() for p in partes):
                    return partes[-1]
    except (OSError, KeyError):
        pass
    return ""


def resumir(texto, largo=56):
    """Primera linea con contenido, sin simbolos de markdown."""
    for linea in str(texto).splitlines():
        limpia = re.sub(r"^[\s#>*\-•\d.)]+", "", linea).replace("**", "").replace("`", "").strip()
        if len(limpia) > 3:
            return corto(limpia, largo)
    return ""


def detalles(datos, estado):
    """(tarea, paso) segun el evento; None deja lo que ya habia."""
    evento = datos.get("hook_event_name", "")
    if evento == "UserPromptSubmit":
        pedido = str(datos.get("prompt", "")).strip()
        if not pedido or pedido.startswith(("<", "[SYSTEM")):
            return None, None
        return corto(pedido), "Pensando"
    if evento == "Notification":
        return None, "Pide permiso" if "permission" in str(datos.get("message", "")).lower() else "Te necesita"
    herramienta = str(datos.get("tool_name", ""))
    entrada = datos.get("tool_input") or {}
    if estado == "esperando":
        return None, "Te hizo una pregunta"
    if evento == "Stop":
        return None, resumir(ultimo_mensaje(datos))  # el reloj muestra con que termino
    if evento != "PostToolUse":
        return None, "" if estado == "listo" else None
    archivo = Path(str(entrada.get("file_path", ""))).name
    if herramienta in ("Edit", "Write", "NotebookEdit"):
        paso = "Editando " + archivo
    elif herramienta == "Read":
        paso = "Leyendo " + archivo
    elif herramienta in ("Bash", "PowerShell"):
        paso = entrada.get("description") or "Corriendo un comando"
    elif herramienta in ("Grep", "Glob"):
        paso = "Buscando en el codigo"
    elif herramienta == "Agent":
        paso = "Delegando una parte"
    elif herramienta in ("WebSearch", "WebFetch"):
        paso = "Buscando en internet"
    else:
        paso = "Usando " + herramienta.split("__")[-1]
    return None, corto(paso)


def main():
    # AVISOS-APAGAR.bat crea este archivo
    if Path(__file__).with_name("apagado").exists():
        return
    from estado import PUERTO, guardar
    datos = json.loads(sys.stdin.buffer.read().decode("utf-8", "replace") or "{}")
    guardar(datos.get("session_id", ""), sys.argv[1], Path(datos.get("cwd", "")).name,
            *detalles(datos, sys.argv[1]))
    encender_servidor(PUERTO)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass

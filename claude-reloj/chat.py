"""Pasa una pregunta del reloj a Claude Code usando la suscripcion (no una clave de API).

Solo platica: se lanza sin herramientas, sin conectores, sin plugins, sin hooks y en una
carpeta vacia, asi que no puede leer archivos ni ejecutar nada en la PC.
"""
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path

AQUI = Path(__file__).parent
CARPETA = AQUI / "chat-vacio"
CUENTA = Path.home() / ".claude-work"  # perfil de Claude Code cuya suscripcion se usa
MODELO = "haiku"                       # rapido y gasta poco del plan
MAX_POR_HORA = 30
SISTEMA = ("Respondes en la pantalla de un reloj. Contesta en espanol, directo y en menos de "
           "40 palabras, sin markdown ni emojis. No tienes herramientas ni acceso a la computadora.")

_candado = threading.Lock()
_usos = []
_historia = []  # (hora, pregunta, respuesta) de los ultimos minutos


def orden(sistema=SISTEMA):
    claude = shutil.which("claude") or str(Path.home() / ".local" / "bin" / ("claude.exe" if os.name == "nt" else "claude"))
    return [claude, "-p", "--model", MODELO, "--tools", "", "--strict-mcp-config",
            "--disable-slash-commands", "--setting-sources", "", "--safe-mode",
            "--no-session-persistence", "--system-prompt", sistema]


def entorno():
    # Sin claves de API (para que cobre a la suscripcion) ni variables de otra sesion
    limpio = {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}
    if CUENTA.exists():
        limpio["CLAUDE_CONFIG_DIR"] = str(CUENTA)
    # en el VPS: la que genera "claude setup-token" (home\ es lo unico que el servicio puede escribir)
    for llave in (AQUI / "home" / "token.txt", AQUI / "token.txt"):
        if llave.exists():
            limpio["CLAUDE_CODE_OAUTH_TOKEN"] = llave.read_text(encoding="utf-8").strip()
            break
    return limpio


def preguntar(texto, contexto=""):
    texto = texto.strip()[:500]
    if not texto:
        return "No escuche la pregunta."
    if not _candado.acquire(blocking=False):
        return "Sigo contestando la anterior."
    try:
        ahora = time.time()
        _usos[:] = [t for t in _usos if ahora - t < 3600]
        if len(_usos) >= MAX_POR_HORA:
            return "Llegaste al limite de preguntas por hora."
        _usos.append(ahora)
        _historia[:] = [h for h in _historia if ahora - h[0] < 600][-3:]
        previo = "".join(f"Antes pregunte: {p}\nRespondiste: {r}\n" for _, p, r in _historia)
        CARPETA.mkdir(exist_ok=True)
        hecho = subprocess.run(orden(), input=(contexto + previo + texto).encode("utf-8"), capture_output=True,
                               timeout=80, cwd=CARPETA, env=entorno(),
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        respuesta = hecho.stdout.decode("utf-8", "replace").strip()
        respuesta = respuesta.replace("`", "").replace("**", "")  # el reloj no dibuja markdown
        if hecho.returncode != 0 or not respuesta:
            return "Claude no contesto: " + (respuesta or hecho.stderr.decode("utf-8", "replace").strip())[:150]
        _historia.append((ahora, texto, respuesta))
        return respuesta[:900]
    except subprocess.TimeoutExpired:
        return "Tardo demasiado, intenta de nuevo."
    except OSError:
        return "No encontre Claude Code en la PC."
    finally:
        _candado.release()

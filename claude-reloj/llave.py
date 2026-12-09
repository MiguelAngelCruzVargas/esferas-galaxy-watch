"""Conectar la cuenta de Claude desde el celular (solo en el VPS).

El reloj muestra un QR que abre /llave en el celular. La pagina arranca "claude setup-token" aqui,
da el enlace para autorizar y recibe el codigo corto que muestra Claude. La llave resultante se guarda
en home/token.txt y nunca se manda de regreso a ningun lado.
Todo exige la clave del reloj; sin ella no se arranca nada."""
import os
import re
import signal
import subprocess
import threading
import time
from pathlib import Path

AQUI = Path(__file__).parent
CASA = AQUI / "home"          # unica carpeta donde el servicio puede escribir
DESTINO = CASA / "token.txt"
MAX_POR_HORA = 6
_candado = threading.Lock()
_proc = {"p": None, "m": None}
_intentos = []
_ANSI = re.compile(r"\x1b\[[0-9;?>]*[ -/]*[@-~]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b[78]")
_URL = re.compile(r"https://claude\.ai/[^\s\x07\x1b]+")
_LLAVE = re.compile(r"(sk-ant-oat[0-9]*-[A-Za-z0-9_\-]{20,})\s")
_CODIGO = re.compile(r"[A-Za-z0-9_\-#.~=%+/]{10,300}")


def conectada():
    return DESTINO.exists()


def salir():
    """Borra la llave de Claude del servidor. Para volver a entrar hay que escanear el QR otra vez."""
    with _candado:
        _cerrar()
        try:
            DESTINO.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            return False
    return True


def limpiar(texto):
    return _ANSI.sub("", texto)


def _leer(buscar, segundos):
    """Lee la salida de claude hasta que `buscar` encuentre algo, termine o se acabe el tiempo."""
    import select
    m = _proc["m"]
    buf, fin = "", time.time() + segundos
    while time.time() < fin:
        if select.select([m], [], [], 0.3)[0]:
            try:
                dato = os.read(m, 65536)
            except OSError:
                break
            if not dato:
                break
            buf += dato.decode("utf-8", "replace")
            hallado = buscar(limpiar(buf))
            if hallado:
                return hallado, limpiar(buf)
        elif _proc["p"].poll() is not None:
            break
    return None, limpiar(buf)


def _cerrar():
    p = _proc["p"]
    if p is not None and p.poll() is None:
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except OSError:
            pass
        p.wait()
    if _proc["m"] is not None:
        try:
            os.close(_proc["m"])
        except OSError:
            pass
    _proc.update(p=None, m=None)
    subprocess.run(["rm", "-rf", str(CASA / ".login")], check=False)


def iniciar():
    """Arranca el inicio de sesion y devuelve el enlace para autorizar en el celular."""
    import fcntl
    import pty
    import struct
    import termios
    with _candado:
        ahora = time.time()
        _intentos[:] = [t for t in _intentos if ahora - t < 3600]
        if len(_intentos) >= MAX_POR_HORA:
            return {"error": "Demasiados intentos. Espera un rato."}
        _intentos.append(ahora)
        _cerrar()
        CASA.mkdir(exist_ok=True)
        m, s = pty.openpty()
        fcntl.ioctl(s, termios.TIOCSWINSZ, struct.pack("HHHH", 50, 2000, 0, 0))  # ancho: que no parta el enlace
        entorno = {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": str(CASA), "TERM": "xterm", "NO_COLOR": "1",
                   "CLAUDE_CONFIG_DIR": str(CASA / ".login"), "BROWSER": "true"}
        p = subprocess.Popen(["claude", "setup-token"], stdin=s, stdout=s, stderr=s, env=entorno,
                             close_fds=True, start_new_session=True, cwd=str(CASA))
        os.close(s)
        _proc.update(p=p, m=m)
        url, _ = _leer(lambda t: (_URL.search(t).group(0) if _URL.search(t) and "Pastecode" in t.replace(" ", "")
                                  else None), 25)
        if not url:
            _cerrar()
            return {"error": "Claude no dio el enlace. Intenta otra vez."}
        return {"url": url}


def codigo(texto):
    """Entrega el codigo que mostro Claude y guarda la llave resultante."""
    texto = texto.strip()
    if not _CODIGO.fullmatch(texto):
        return {"ok": False, "error": "Ese código no parece válido."}
    with _candado:
        p = _proc["p"]
        if p is None or p.poll() is not None:
            return {"ok": False, "error": "Empieza otra vez desde el paso 1."}
        os.write(_proc["m"], texto.encode() + b"\r")

        def buscar(t):
            coincide = _LLAVE.search(t)
            if coincide:
                return coincide.group(1)
            if re.search(r"error|invalid|failed|expired", t, re.I):
                return "!"
            return None
        resultado, salida = _leer(buscar, 50)
        _cerrar()
    if not resultado or resultado == "!":
        return {"ok": False, "error": "Claude no aceptó el código. Empieza otra vez desde el paso 1."}
    umask = os.umask(0o077)
    try:
        DESTINO.write_text(resultado, encoding="utf-8")
    finally:
        os.umask(umask)
    return {"ok": True}


PAGINA = """<!doctype html><html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="no-referrer">
<title>Conectar Claude</title>
<style>body{font:18px system-ui;background:#141413;color:#f0eee6;margin:0;padding:24px;max-width:480px}
button,a.b{display:block;width:100%;box-sizing:border-box;padding:16px;margin:14px 0;border:0;border-radius:14px;
background:#d97757;color:#141413;font:600 18px system-ui;text-align:center;text-decoration:none}
input{width:100%;box-sizing:border-box;padding:14px;border-radius:12px;border:1px solid #8c877d;background:#1f1e1c;
color:#f0eee6;font-size:16px}#m{margin-top:16px;color:#f2b84b}.o{display:none}small{color:#8c877d}</style>
<h2>Conectar Claude al reloj</h2>
<button id="a">1. Entrar con Claude</button>
<div id="p" class="o"><a class="b" id="l" target="_blank" rel="noopener">2. Autorizar en Claude</a>
<p><small>Autoriza, copia el código que te muestra y vuelve a esta pestaña.</small></p>
<input id="c" placeholder="3. Pega el código aquí" autocomplete="off" autocapitalize="off" spellcheck="false">
<button id="g">Conectar</button></div>
<p id="m"></p>
<script>
const K=decodeURIComponent(location.hash.slice(1));history.replaceState(null,"",location.pathname);
const $=i=>document.getElementById(i),m=t=>{$("m").textContent=t};
if(!K)m("Escanea otra vez el QR del reloj.");
async function api(r,d){const x=await fetch(r,{method:"POST",headers:{"X-Clave":K},body:JSON.stringify(d||{})});
if(!x.ok)throw 0;return x.json()}
$("a").onclick=async()=>{m("Preparando…");try{const r=await api("/llave/iniciar");
if(r.url){$("l").href=r.url;$("p").classList.remove("o");$("a").style.display="none";m("")}else m(r.error||"No se pudo.")}
catch(e){m("No autorizado. Escanea otra vez el QR del reloj.")}};
$("g").onclick=async()=>{m("Conectando… tarda unos segundos");try{const r=await api("/llave/codigo",{codigo:$("c").value});
m(r.ok?"Listo. Ya puedes usar Hablar en el reloj.":(r.error||"No funcionó."));if(r.ok)$("p").classList.add("o")}
catch(e){m("No autorizado. Escanea otra vez el QR del reloj.")}};
</script></html>"""

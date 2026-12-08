"""Servidor para el reloj. Solo atiende desde la red local y con la clave correcta:

GET /estado           en que va Claude Code
GET /esperar?desde=T  no contesta hasta que algo termina o te necesita (asi el reloj no pregunta a cada rato)
POST /preguntar       una pregunta de platica escrita (ver chat.py: sin herramientas)
POST /voz             lo mismo, dictada: se transcribe aqui (ver voz.py)
"""
import hmac
import ipaddress
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from chat import preguntar
from estado import PUERTO, aviso, hay_trabajo, resumen
from voz import transcribir

CLAVE = (Path(__file__).parent / "clave.txt").read_text(encoding="utf-8").strip()
ESPERA = 240  # segundos como mucho antes de contestar "nada nuevo"


def contexto():
    r = resumen()
    if not r.get("sesiones"):
        return "Dato: ahora no hay tareas de Claude Code corriendo en la PC.\n"
    return (f"Dato (usalo solo si preguntan en que vas): Claude Code en la PC esta '{r['estado']}' "
            f"en el proyecto {r['proyecto']}. Se le pidio: {r.get('tarea', '')}. Ultimo paso: {r.get('paso', '')}.\n")


class Manejador(BaseHTTPRequestHandler):
    timeout = 10

    def autorizado(self, *rutas):
        origen = ipaddress.ip_address(self.client_address[0])
        clave = self.headers.get("X-Clave", "")
        return (origen.is_private and urlsplit(self.path).path in rutas
                and hmac.compare_digest(clave.encode(), CLAVE.encode()))

    def do_GET(self):
        if not self.autorizado("/estado", "/esperar"):
            self.send_error(404)
            return
        partes = urlsplit(self.path)
        if partes.path == "/estado":
            self.responder(resumen())
            return
        try:
            desde = float(parse_qs(partes.query).get("desde", ["0"])[0])
        except ValueError:
            desde = 0.0
        desde = desde or time.time()
        limite = time.time() + ESPERA
        while time.time() < limite:
            nuevo = aviso(desde)
            if nuevo:
                self.responder({"evento": nuevo["estado"], "proyecto": nuevo.get("proyecto", ""),
                                "desde": nuevo["inicio"], "activo": True})
                return
            time.sleep(1)
        self.responder({"evento": "", "desde": desde, "activo": hay_trabajo()})

    def do_POST(self):
        largo = self.headers.get("Content-Length", "")
        ruta = urlsplit(self.path).path
        maximo = 1_500_000 if ruta == "/voz" else 4000
        if not (self.autorizado("/preguntar", "/voz") and largo.isdigit() and 0 < int(largo) <= maximo):
            self.send_error(404)
            return
        cuerpo = self.rfile.read(int(largo))
        if ruta == "/voz":
            try:
                texto = transcribir(cuerpo)
            except Exception as error:
                self.responder({"texto": "", "respuesta": f"No pude entender el audio en la PC: {error}"[:200]})
                return
            if not texto:
                self.responder({"texto": "", "respuesta": "No te escuche bien, intenta otra vez."})
                return
        else:
            try:
                texto = str(json.loads(cuerpo)["texto"])
            except (ValueError, KeyError, TypeError):
                self.send_error(400)
                return
        self.responder({"texto": texto, "respuesta": preguntar(texto, contexto())})

    def responder(self, datos):
        cuerpo = json.dumps(datos).encode()
        try:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(cuerpo)))
            self.end_headers()
            self.wfile.write(cuerpo)
        except OSError:
            pass  # el reloj colgo antes

    def log_message(self, *args):
        pass


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False  # en Windows evita dos copias en el mismo puerto
    daemon_threads = True


if __name__ == "__main__":
    Servidor(("0.0.0.0", PUERTO), Manejador).serve_forever()

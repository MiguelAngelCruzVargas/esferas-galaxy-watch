"""Servidor para el reloj. Solo atiende desde la red local y con la clave correcta:

GET /estado      en que va Claude Code
POST /preguntar  una pregunta de platica (ver chat.py: sin herramientas)
"""
import hmac
import ipaddress
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from chat import preguntar
from estado import PUERTO, resumen

CLAVE = (Path(__file__).parent / "clave.txt").read_text(encoding="utf-8").strip()


class Manejador(BaseHTTPRequestHandler):
    timeout = 5

    def autorizado(self, ruta):
        origen = ipaddress.ip_address(self.client_address[0])
        clave = self.headers.get("X-Clave", "")
        return (origen.is_private and self.path == ruta
                and hmac.compare_digest(clave.encode(), CLAVE.encode()))

    def do_GET(self):
        if not self.autorizado("/estado"):
            self.send_error(404)
            return
        self.responder(resumen())

    def do_POST(self):
        largo = self.headers.get("Content-Length", "")
        if not (self.autorizado("/preguntar") and largo.isdigit() and 0 < int(largo) <= 4000):
            self.send_error(404)
            return
        try:
            texto = str(json.loads(self.rfile.read(int(largo)))["texto"])
        except (ValueError, KeyError, TypeError):
            self.send_error(400)
            return
        self.responder({"respuesta": preguntar(texto)})

    def responder(self, datos):
        cuerpo = json.dumps(datos).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *args):
        pass


class Servidor(ThreadingHTTPServer):
    allow_reuse_address = False  # en Windows evita dos copias en el mismo puerto


if __name__ == "__main__":
    Servidor(("0.0.0.0", PUERTO), Manejador).serve_forever()

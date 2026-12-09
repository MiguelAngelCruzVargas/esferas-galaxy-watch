"""Servidor para el reloj. Corre en la PC (red local) o en un VPS detras de HTTPS; siempre pide la clave:

GET /estado           en que va Claude Code
GET /cara             la frase para la caratula (ver frase.py)
GET /esperar?desde=T  no contesta hasta que algo termina o te necesita (asi el reloj no pregunta a cada rato)
POST /preguntar       una pregunta de platica escrita (ver chat.py: sin herramientas)
POST /voz             lo mismo, dictada: se transcribe aqui (ver voz.py)
POST /sesiones        (solo en el VPS) la PC copia ahi en que va Claude Code
POST /permiso         (solo en el VPS) la PC pregunta si/no; espera si hay un reloj en "Avisame"
POST /responder       (solo en el VPS) el reloj contesta (firmado; ver permiso.py)
POST /vincular/ofrecer, /vincular/reclamar y GET /vincular/estado  (solo en el VPS) vincular una PC nueva con el reloj
GET /llave, POST /llave/iniciar y /llave/codigo  (solo en el VPS) conectar la cuenta de Claude desde el celular

Si existe vps.txt (la direccion del VPS), el de la PC solo le va reenviando las sesiones.
"""
import hmac
import ipaddress
import json
import os
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from avisos import avisar, cambios
from chat import preguntar
from frase import frase
import llave
import pcs
import vincular
from estado import PUERTO, aviso, exportar, hay_trabajo, importar, resumen
from recordatorios import entender
from voz import transcribir

CLAVE = (Path(__file__).parent / "clave.txt").read_text(encoding="utf-8").strip()
ESPERA = 240  # segundos como mucho antes de contestar "nada nuevo"
EN_VPS = bool(os.environ.get("RELOJ_VPS"))
DESTINO = Path(__file__).parent / "vps.txt"
VIGIA = {"t": 0.0, "mira": 0.0, "turno": 0}  # ultima vez que el reloj esperaba avisos y cual es su conexion mas nueva
PERMISO = {}            # a lo mucho una pregunta a la vez, solo en memoria
candado_permiso = threading.Lock()
RUTAS_PC = ("/sesiones", "/permiso", "/pc/hola", "/pc/baja")  # lo unico que puede hacer la clave propia de una PC


def preguntar_permiso(datos):
    """La PC espera aqui la respuesta del reloj (si hay reloj escuchando)."""
    contestado = threading.Event()
    with candado_permiso:
        ahora = time.time()
        # hay reloj si esta en "Avisame" o si la app Claude esta abierta con la pantalla encendida
        if PERMISO or (ahora - VIGIA["t"] > 20 and ahora - VIGIA["mira"] > 7):
            return {"hay_reloj": False}
        PERMISO.update(id=str(datos["id"])[:40], proyecto=str(datos["proyecto"])[:40],
                       detalle=str(datos["detalle"])[:400], si=bool(datos["si"]), entregado=False,
                       evento=contestado, respuesta={})
    contestado.wait(60)
    with candado_permiso:
        respuesta = PERMISO.get("respuesta", {})
        PERMISO.clear()
    return {"hay_reloj": True, **respuesta}


def responder_permiso(datos):
    with candado_permiso:
        if not PERMISO or PERMISO["id"] != datos["id"] or datos["decision"] not in ("si", "no"):
            return {"ok": False}
        PERMISO["respuesta"] = {"decision": datos["decision"], "firma": str(datos["firma"])[:128]}
        PERMISO["evento"].set()
    return {"ok": True}


def permiso_nuevo():
    with candado_permiso:
        if not PERMISO or PERMISO["entregado"]:
            return None
        PERMISO["entregado"] = True
        return {k: PERMISO[k] for k in ("id", "proyecto", "detalle", "si")}


def contexto():
    r = resumen()
    if not r.get("sesiones"):
        return "Dato: ahora no hay tareas de Claude Code corriendo en la PC.\n"
    return (f"Dato (usalo solo si preguntan en que vas): Claude Code en la PC esta '{r['estado']}' "
            f"en el proyecto {r['proyecto']}. Se le pidio: {r.get('tarea', '')}. Ultimo paso: {r.get('paso', '')}.\n")


class Manejador(BaseHTTPRequestHandler):
    timeout = 10

    pc = None   # la PC vinculada que hizo esta peticion, si uso su clave propia (solo en el VPS)

    def autorizado(self, *rutas):
        origen = ipaddress.ip_address(self.client_address[0])
        ruta = urlsplit(self.path).path
        if not (origen.is_private and ruta in rutas):
            return False
        clave = self.headers.get("X-Clave", "")
        if hmac.compare_digest(clave.encode(), CLAVE.encode()):
            return True      # la del reloj: puede todo
        if EN_VPS and ruta in RUTAS_PC:
            self.pc = pcs.buscar(clave)
            return self.pc is not None
        return False

    def pagina(self):
        cuerpo = llave.PAGINA.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(cuerpo)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
                         "connect-src 'self'; form-action 'none'; base-uri 'none'")
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        if EN_VPS and urlsplit(self.path).path == "/llave" and ipaddress.ip_address(self.client_address[0]).is_private:
            self.pagina()  # solo la pagina; todo lo que hace algo exige la clave
            return
        if not self.autorizado("/estado", "/esperar", "/cara", *(("/vincular/estado", "/pcs") if EN_VPS else ())):
            self.send_error(404)
            return
        partes = urlsplit(self.path)
        if partes.path == "/pcs":
            self.responder({"pcs": pcs.lista(), "claude": llave.conectada()})
            return
        if partes.path == "/vincular/estado":
            self.responder({"reclamada": vincular.reclamada()})
            return
        if partes.path == "/estado":
            datos = resumen()
            if "mirando=1" in partes.query:  # la app Claude abierta: puede contestar permisos sin "Avisame"
                VIGIA["mira"] = time.time()
                pedido = permiso_nuevo()
                if pedido:
                    datos = dict(datos, permiso=pedido)
            self.responder(datos)
            return
        if partes.path == "/cara":
            self.responder({"frase": frase()})
            return
        try:
            desde = float(parse_qs(partes.query).get("desde", ["0"])[0])
        except ValueError:
            desde = 0.0
        desde = desde or time.time()
        limite = time.time() + ESPERA
        with candado_permiso:
            VIGIA["turno"] += 1
            turno = VIGIA["turno"]
        while time.time() < limite:
            # Si el reloj perdio la red, su conexion vieja sigue abierta aqui: no debe tragarse el permiso
            vigente = turno == VIGIA["turno"]
            if vigente:
                VIGIA["t"] = time.time()
            pedido = permiso_nuevo() if vigente else None
            if pedido:
                self.responder({"evento": "permiso", "desde": desde, "activo": True, "permiso": pedido})
                return
            nuevo = aviso(desde)
            if nuevo:
                self.responder({"evento": nuevo["estado"], "proyecto": nuevo.get("proyecto", ""),
                                "detalle": nuevo.get("paso", ""), "desde": nuevo["inicio"], "activo": hay_trabajo()})
                return
            time.sleep(1)
        self.responder({"evento": "", "desde": desde, "activo": hay_trabajo()})

    def do_POST(self):
        largo = self.headers.get("Content-Length", "")
        ruta = urlsplit(self.path).path
        maximo = {"/voz": 1_500_000, "/sesiones": 40_000}.get(ruta, 4000)
        if (EN_VPS and ruta == "/vincular/reclamar" and largo.isdigit() and 0 < int(largo) <= 1000
                and ipaddress.ip_address(self.client_address[0]).is_private):
            try:  # la PC nueva aun no tiene clave: la protegen el codigo, los 5 minutos y el tope de intentos
                paquete = vincular.reclamar(json.loads(self.rfile.read(int(largo)))["id"], pcs.registrar)
            except (ValueError, KeyError, TypeError):
                self.send_error(400)
                return
            if paquete is None:
                self.send_error(404)
            else:
                self.responder(paquete)
            return
        rutas = ("/preguntar", "/voz")
        if EN_VPS:
            rutas += ("/sesiones", "/permiso", "/responder", "/llave/iniciar", "/llave/codigo", "/vincular/ofrecer",
                      "/pc/hola", "/pc/baja", "/pcs/quitar", "/llave/salir")
        if not (self.autorizado(*rutas) and largo.isdigit() and 0 < int(largo) <= maximo):
            self.send_error(404)
            return
        cuerpo = self.rfile.read(int(largo))
        if ruta == "/sesiones":
            try:
                antes = exportar()
                importar(json.loads(cuerpo)["sesiones"])
                avisar(cambios(antes, exportar()))
            except (ValueError, KeyError, TypeError, AttributeError):
                self.send_error(400)
                return
            self.responder({"ok": True})
            return
        if ruta == "/pc/hola":      # la PC recien vinculada dice como se llama (y prueba que su clave sirve)
            try:
                nombre = json.loads(cuerpo).get("nombre", "")
            except (ValueError, AttributeError):
                nombre = ""
            if self.pc:
                pcs.nombrar(self.pc["id"], nombre)
            self.responder({"ok": True})
            return
        if ruta == "/pc/baja":      # la PC se desinstala y avisa
            self.responder({"ok": bool(self.pc) and pcs.quitar(self.pc["id"])})
            return
        if ruta == "/pcs/quitar":   # desde el reloj
            try:
                self.responder({"ok": pcs.quitar(json.loads(cuerpo)["id"])})
            except (ValueError, KeyError, TypeError):
                self.send_error(400)
            return
        if ruta == "/llave/salir":  # desde el reloj: cerrar la sesion de Claude del servidor
            self.responder({"ok": llave.salir()})
            return
        if ruta == "/vincular/ofrecer":
            try:
                self.responder(vincular.ofrecer(json.loads(cuerpo)))
            except (ValueError, KeyError, TypeError):
                self.send_error(400)
            return
        if ruta == "/llave/iniciar":
            self.responder(llave.iniciar())
            return
        if ruta == "/llave/codigo":
            try:
                self.responder(llave.codigo(str(json.loads(cuerpo)["codigo"])))
            except (ValueError, KeyError, TypeError):
                self.send_error(400)
            return
        if ruta in ("/permiso", "/responder"):
            try:
                datos = json.loads(cuerpo)
                self.responder((preguntar_permiso if ruta == "/permiso" else responder_permiso)(datos))
            except (ValueError, KeyError, TypeError):
                self.send_error(400)
            return
        if ruta == "/voz":
            try:
                texto = transcribir(cuerpo)
            except Exception as error:
                self.responder({"texto": "", "respuesta": f"No pude entender el audio en el servidor: {error}"[:200]})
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
        orden = entender(texto)  # "recuerdame ...": se contesta aqui y lo guarda el reloj
        if orden:
            self.responder({"texto": texto, **orden})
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
    # en Windows evita dos copias en el mismo puerto; en Linux permite reiniciar sin esperar
    allow_reuse_address = os.name != "nt"
    daemon_threads = True


def reenviar(url):
    """Copia las sesiones al VPS cuando cambian (y de vez en cuando por si el VPS se reinicio)."""
    enviado, cuando = None, 0.0
    while True:
        todo = exportar()
        if todo != enviado or time.time() - cuando > 300:
            pedido = urllib.request.Request(url + "/sesiones", json.dumps({"sesiones": todo}).encode(),
                                            {"X-Clave": CLAVE, "Content-Type": "application/json"})
            try:
                urllib.request.urlopen(pedido, timeout=10).read()
                enviado, cuando = todo, time.time()
            except OSError:
                time.sleep(30)  # sin internet: se intenta despues
        time.sleep(3)


if __name__ == "__main__":
    servidor = Servidor((os.environ.get("RELOJ_HOST", "0.0.0.0"), PUERTO), Manejador)
    if not EN_VPS and DESTINO.exists():  # despues de abrir el puerto: solo una copia reenvia
        url = DESTINO.read_text(encoding="utf-8").strip()
        if url.startswith("https://"):
            threading.Thread(target=reenviar, args=(url,), daemon=True).start()
    servidor.serve_forever()

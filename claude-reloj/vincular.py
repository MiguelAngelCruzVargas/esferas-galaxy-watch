"""Vincular una PC nueva con el reloj, sin copiar archivos a mano.

El reloj muestra un codigo de 12 letras. Con el cifra la direccion, la clave y la firma y deja el
resultado cifrado en el servidor por 5 minutos y una sola vez. La PC nueva escribe el codigo, baja el
paquete y lo descifra aqui mismo: el servidor solo ve datos cifrados y nunca el codigo.

Cifrado con libreria estandar: PBKDF2-HMAC-SHA256 saca dos llaves; los datos se mezclan con un flujo
HMAC-SHA256 en modo contador y se sellan con HMAC (cifrar y luego autenticar)."""
import hashlib
import hmac
import json
import threading
import time

ALFABETO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"   # sin 0, O, 1, I, L para no confundirlos
VUELTAS = 50_000
VUELTAS_ID = 20_000
VIGENCIA = 300
MAX_INTENTOS = 20      # por ventana de 10 minutos, entre todos: el codigo no se puede adivinar a golpes
VENTANA = 600


def normalizar(codigo):
    return "".join(c for c in str(codigo).upper() if c in ALFABETO)


def llaves(codigo, sal):
    k = hashlib.pbkdf2_hmac("sha256", normalizar(codigo).encode(), sal, VUELTAS, 64)
    return k[:32], k[32:]


def identificador(codigo):
    """Lo calcula la PC sin conocer la sal. Va lento a proposito: no sirve para adivinar el codigo."""
    return hashlib.pbkdf2_hmac("sha256", normalizar(codigo).encode(), b"reloj-id", VUELTAS_ID, 8).hex()


def _flujo(llave, nonce, largo):
    salida, i = b"", 0
    while len(salida) < largo:
        salida += hmac.new(llave, nonce + i.to_bytes(4, "big"), hashlib.sha256).digest()
        i += 1
    return salida[:largo]


def sellar(codigo, datos, sal, nonce):
    """Lo mismo que hace el reloj (VincularActivity.java). Se usa en las pruebas."""
    cifra, mac = llaves(codigo, sal)
    texto = json.dumps(datos).encode()
    cifrado = bytes(a ^ b for a, b in zip(texto, _flujo(cifra, nonce, len(texto))))
    return {"id": identificador(codigo), "sal": sal.hex(), "nonce": nonce.hex(), "datos": cifrado.hex(),
            "tag": hmac.new(mac, nonce + cifrado, hashlib.sha256).hexdigest()}


def abrir(codigo, paquete):
    """Descifra el paquete bajado del servidor. Lanza ValueError si el codigo no es el correcto."""
    sal, nonce, cifrado = (bytes.fromhex(paquete[k]) for k in ("sal", "nonce", "datos"))
    cifra, mac = llaves(codigo, sal)
    esperado = hmac.new(mac, nonce + cifrado, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(esperado, str(paquete["tag"])):
        raise ValueError("codigo incorrecto")
    texto = bytes(a ^ b for a, b in zip(cifrado, _flujo(cifra, nonce, len(cifrado))))
    return json.loads(texto)


# ---- lado servidor (solo en el VPS) ----
_candado = threading.Lock()
_oferta = {}
_intentos = []


def ofrecer(datos):
    campos = {k: str(datos[k]) for k in ("id", "sal", "nonce", "datos", "tag")}
    if sum(map(len, campos.values())) > 3000:
        raise ValueError("muy grande")
    # opcional: la PC nueva tendra su propia clave; aqui solo viaja su huella (ver pcs.py)
    pc = {"id": str(datos.get("pc_id", ""))[:16], "hash": str(datos.get("pc_hash", ""))[:64]}
    with _candado:
        _oferta.clear()
        _oferta.update(campos, t=time.time(), reclamada=False, pc=pc)
    return {"ok": True}


def reclamar(identificador_, al_reclamar=None):
    """Entrega el paquete una sola vez. No pide clave (la PC nueva aun no la tiene); la proteccion
    es el codigo de 12 letras, los 5 minutos y el tope de intentos."""
    ahora = time.time()
    with _candado:
        _intentos[:] = [t for t in _intentos if ahora - t < VENTANA]
        if len(_intentos) >= MAX_INTENTOS:
            return None
        _intentos.append(ahora)
        if (not _oferta or _oferta.get("reclamada") or ahora - _oferta["t"] > VIGENCIA
                or not hmac.compare_digest(_oferta["id"], str(identificador_))):
            return None
        paquete = {k: _oferta[k] for k in ("sal", "nonce", "datos", "tag")}
        pc = _oferta.get("pc")
        if al_reclamar and pc and pc["id"] and pc["hash"]:
            al_reclamar(pc["id"], pc["hash"])
        _oferta.clear()
        _oferta.update(reclamada=True, t=ahora)
        return paquete


def reclamada():
    with _candado:
        return bool(_oferta.get("reclamada")) and time.time() - _oferta.get("t", 0) < VIGENCIA

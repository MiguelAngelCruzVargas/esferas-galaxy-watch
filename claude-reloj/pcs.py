"""PCs vinculadas al reloj (solo en el VPS), cada una con su propia clave para poder quitarla desde el reloj.

El reloj genera una clave distinta por cada PC, la manda cifrada en el paquete de vinculacion y deja aqui
solo su huella (SHA-256). Una PC con su clave solo puede mandar sesiones y pedir permisos; no puede contestarlos,
ni ver ni quitar otras PCs. Al quitarla desde el reloj, su clave deja de servir en el acto.
Se guarda en home/pcs.json (la unica carpeta donde el servicio puede escribir)."""
import hashlib
import hmac
import json
import os
import threading
import time
from pathlib import Path

ARCHIVO = Path(__file__).parent / "home" / "pcs.json"
MAXIMO = 10
_candado = threading.Lock()
_pcs = []           # [{"id", "hash", "nombre", "creada", "visto"}]
_cargado = False
_guardado = 0.0


def _cargar():
    global _cargado
    if _cargado:
        return
    _cargado = True
    try:
        datos = json.loads(ARCHIVO.read_text(encoding="utf-8"))
        _pcs[:] = [p for p in datos if all(k in p for k in ("id", "hash"))]
    except (OSError, ValueError, TypeError):
        _pcs.clear()


def _guardar(forzar=True):
    global _guardado
    if not forzar and time.time() - _guardado < 120:
        return
    _guardado = time.time()
    try:
        ARCHIVO.parent.mkdir(exist_ok=True)
        temporal = ARCHIVO.with_suffix(".tmp")
        temporal.write_text(json.dumps(_pcs), encoding="utf-8")
        os.replace(temporal, ARCHIVO)
    except OSError:
        pass


def huella(clave):
    return hashlib.sha256(clave.encode()).hexdigest()


def registrar(id_, hash_):
    """Se llama cuando la PC nueva reclama su paquete."""
    id_, hash_ = str(id_)[:16], str(hash_)[:64]
    if len(hash_) != 64 or not id_:
        return False
    with _candado:
        _cargar()
        _pcs[:] = [p for p in _pcs if p["id"] != id_]
        ahora = time.time()
        _pcs.append({"id": id_, "hash": hash_, "nombre": "PC nueva", "creada": ahora, "visto": ahora})
        del _pcs[:-MAXIMO]            # las mas viejas salen si pasan de 10
        _guardar()
    return True


def buscar(clave):
    """La PC a la que pertenece esta clave, o None. Marca que se uso."""
    if not clave:
        return None
    h = huella(clave)
    with _candado:
        _cargar()
        for p in _pcs:
            if hmac.compare_digest(p["hash"], h):
                p["visto"] = time.time()
                _guardar(forzar=False)
                return dict(p)
    return None


def nombrar(id_, nombre):
    nombre = " ".join(str(nombre).split())[:24] or "PC"
    with _candado:
        _cargar()
        for p in _pcs:
            if p["id"] == id_:
                p["nombre"] = nombre
                _guardar()
                return True
    return False


def quitar(id_):
    with _candado:
        _cargar()
        antes = len(_pcs)
        _pcs[:] = [p for p in _pcs if p["id"] != str(id_)]
        if len(_pcs) != antes:
            _guardar()
            return True
    return False


def lista():
    """Para el reloj: sin huellas, solo lo que se muestra. 'hace' = segundos desde que se uso."""
    with _candado:
        _cargar()
        ahora = time.time()
        return [{"id": p["id"], "nombre": p.get("nombre", "PC"), "hace": int(ahora - p.get("visto", ahora))}
                for p in sorted(_pcs, key=lambda p: -p.get("visto", 0))]

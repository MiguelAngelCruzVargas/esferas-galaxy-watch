"""Estado de las sesiones de Claude Code: un archivo pequeno por sesion."""
import json
import os
import re
import time
from pathlib import Path

CARPETA = Path(__file__).parent / "sesiones"
PUERTO = int(os.environ.get("RELOJ_PUERTO", "8765"))


def guardar(sesion, estado, proyecto, tarea=None, paso=None):
    CARPETA.mkdir(exist_ok=True)
    archivo = CARPETA / (re.sub(r"[^A-Za-z0-9_-]", "", sesion)[:80] or "sin-id")
    if estado == "fin":
        archivo.unlink(missing_ok=True)
        return
    # "inicio" solo cambia al cambiar de estado, para contar cuanto lleva
    ahora = time.time()
    inicio = ahora
    antes = {}
    try:
        antes = json.loads(archivo.read_text(encoding="utf-8"))
        if antes["estado"] == estado:
            inicio = antes.get("inicio", ahora)
    except (OSError, ValueError, KeyError):
        pass
    tarea = antes.get("tarea", "") if tarea is None else tarea
    paso = antes.get("paso", "") if paso is None else paso
    archivo.write_text(json.dumps({"estado": estado, "proyecto": proyecto, "t": ahora, "inicio": inicio,
                                   "tarea": tarea, "paso": paso}), encoding="utf-8")


def exportar():
    """Todas las sesiones, para copiarlas al servidor de internet."""
    todo = {}
    for archivo in CARPETA.glob("*") if CARPETA.exists() else []:
        try:
            todo[archivo.name] = json.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return todo


def importar(todo):
    """Deja la carpeta igual a lo que mando la PC (solo los campos conocidos)."""
    CARPETA.mkdir(exist_ok=True)
    nombres = set()
    for nombre, d in list(todo.items())[:20]:
        nombre = re.sub(r"[^A-Za-z0-9_-]", "", str(nombre))[:80]
        if not nombre:
            continue
        limpio = {"estado": str(d["estado"])[:20], "proyecto": str(d["proyecto"])[:80], "t": float(d["t"]),
                  "inicio": float(d["inicio"]), "tarea": str(d.get("tarea", ""))[:200],
                  "paso": str(d.get("paso", ""))[:200]}
        (CARPETA / nombre).write_text(json.dumps(limpio), encoding="utf-8")
        nombres.add(nombre)
    for archivo in CARPETA.glob("*"):
        if archivo.name not in nombres:
            archivo.unlink(missing_ok=True)


def leer():
    for archivo in CARPETA.glob("*") if CARPETA.exists() else []:
        try:
            yield json.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue


def aviso(desde):
    """La primera sesion que termino o empezo a necesitarte despues de 'desde'."""
    for dato in leer():
        if dato.get("estado") in ("listo", "esperando") and dato.get("inicio", 0) > desde:
            return dato
    return None


def hay_trabajo():
    ahora = time.time()
    return any(d.get("estado") in ("trabajando", "esperando") and ahora - d.get("t", 0) < 45 * 60 for d in leer())


def resumen():
    """Lo mas urgente primero: esperando tu permiso, luego trabajando, luego listo."""
    ahora = time.time()
    sesiones = []
    for archivo in CARPETA.glob("*") if CARPETA.exists() else []:
        try:
            dato = json.loads(archivo.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        edad = ahora - dato["t"]
        if edad > 6 * 3600:
            archivo.unlink(missing_ok=True)
            continue
        # Una sesion cerrada de golpe no debe quedarse "trabajando" para siempre
        if dato["estado"] == "trabajando" and edad > 45 * 60:
            dato["estado"] = "listo"
        sesiones.append(dato)
    for buscado in ("esperando", "trabajando", "listo"):
        grupo = [s for s in sesiones if s["estado"] == buscado]
        if grupo:
            ultima = max(grupo, key=lambda s: s["t"])
            return {"estado": buscado, "proyecto": ultima["proyecto"], "sesiones": len(grupo),
                    "tarea": ultima.get("tarea", ""), "paso": ultima.get("paso", ""),
                    "hace": int(ahora - ultima.get("inicio", ultima["t"]))}
    return {"estado": "listo", "proyecto": "", "sesiones": 0}

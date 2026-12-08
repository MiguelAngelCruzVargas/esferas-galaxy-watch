"""Estado de las sesiones de Claude Code: un archivo pequeno por sesion."""
import json
import re
import time
from pathlib import Path

CARPETA = Path(__file__).parent / "sesiones"
PUERTO = 8765


def guardar(sesion, estado, proyecto):
    CARPETA.mkdir(exist_ok=True)
    archivo = CARPETA / (re.sub(r"[^A-Za-z0-9_-]", "", sesion)[:80] or "sin-id")
    if estado == "fin":
        archivo.unlink(missing_ok=True)
        return
    # "inicio" solo cambia al cambiar de estado, para contar cuanto lleva
    ahora = time.time()
    inicio = ahora
    try:
        antes = json.loads(archivo.read_text(encoding="utf-8"))
        if antes["estado"] == estado:
            inicio = antes.get("inicio", ahora)
    except (OSError, ValueError, KeyError):
        pass
    archivo.write_text(json.dumps({"estado": estado, "proyecto": proyecto, "t": ahora, "inicio": inicio}),
                       encoding="utf-8")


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
                    "hace": int(ahora - ultima.get("inicio", ultima["t"]))}
    return {"estado": "listo", "proyecto": "", "sesiones": 0}

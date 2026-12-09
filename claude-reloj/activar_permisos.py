"""Pone o quita el hook del reloj en la configuracion de Claude Code. Lo corre el dueno, a proposito.

    python activar_permisos.py          activa
    python activar_permisos.py quitar   desactiva
"""
import json
import shutil
import sys
from pathlib import Path

HOOK = Path(__file__).with_name("permiso.py")
MARCA = "claude-reloj/permiso.py"


def cambiar(archivo, quitar):
    datos = json.loads(archivo.read_text(encoding="utf-8"))
    hooks = datos.setdefault("hooks", {})
    grupos = [g for g in hooks.get("PermissionRequest", [])
              if not any(MARCA in h.get("command", "") for h in g.get("hooks", []))]
    if not quitar:
        orden = f'"{Path(sys.executable).as_posix()}" "{HOOK.as_posix()}"'
        grupos.append({"hooks": [{"type": "command", "command": orden, "timeout": 90}]})
    if grupos:
        hooks["PermissionRequest"] = grupos
    else:
        hooks.pop("PermissionRequest", None)
    shutil.copy2(archivo, archivo.with_name(archivo.name + ".antes-reloj"))
    archivo.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    quitar = sys.argv[1:] == ["quitar"]
    casa = Path.home()
    for archivo in (casa / ".claude-work" / "settings.json", casa / ".claude" / "settings.json"):
        if archivo.exists():
            cambiar(archivo, quitar)
            print(("Quitado de " if quitar else "Activado en ") + str(archivo))
    print("Listo. Vale para las sesiones de Claude Code que abras a partir de ahora.")

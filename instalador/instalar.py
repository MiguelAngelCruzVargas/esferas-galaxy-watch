"""Instalador de Reloj Claude para una PC: conecta Claude Code con tu reloj.

Que hace (todo se lee aqui, no hay programas ocultos):
  1. Copia los archivos de Python (carpeta archivos\\) a %LOCALAPPDATA%\\RelojClaude.
  2. Te pide el codigo que muestra el reloj y baja de tu servidor la direccion, la clave y la firma,
     cifradas con ese codigo. Quedan solo en esa carpeta.
  3. Pone los avisos de Claude Code en su configuracion (con copia de respaldo). Dejar que el reloj conteste
     los permisos Si/No es una pregunta aparte.
Para quitarlo todo: Desinstalar.cmd.   Solo usa la libreria estandar de Python."""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

AQUI = Path(__file__).resolve().parent
ARCHIVOS = ["hook.py", "estado.py", "servidor.py", "avisos.py", "chat.py", "frase.py", "llave.py",
            "voz.py", "recordatorios.py", "permiso.py", "vincular.py"]
# (evento de Claude Code, argumento de hook.py, filtro, extras): igual que los avisos del reloj
EVENTOS = [("UserPromptSubmit", "trabajando", None, {}),
           ("PreToolUse", "esperando", "AskUserQuestion|ExitPlanMode", {}),
           ("PostToolUse", "trabajando", None, {"async": True}),
           ("Notification", "esperando", "permission_prompt|elicitation_dialog", {}),
           ("Stop", "listo", None, {}),
           ("SessionEnd", "fin", None, {})]
MARCAS = ("hook.py", "permiso.py")
DUENO = ("RelojClaude", "claude-reloj")   # solo se tocan los avisos que ya son de este proyecto


def fuente():
    """Donde estan los archivos: junto al instalador (paquete) o en claude-reloj (repositorio)."""
    for c in (AQUI / "archivos", AQUI.parent / "claude-reloj"):
        if all((c / a).exists() for a in ARCHIVOS):
            return c
    raise SystemExit("Faltan archivos del programa. Usa el paquete completo (RelojClaude-Instalador.zip).")


def verificar(origen):
    lista = origen / "SHA256SUMS.txt"
    if not lista.exists():
        return "sin lista de huellas (se corre desde el repositorio)"
    for linea in lista.read_text(encoding="utf-8").splitlines():
        huella, nombre = linea.split(None, 1)
        real = hashlib.sha256((origen / nombre.strip().lstrip("*")).read_bytes()).hexdigest()
        if real != huella:
            raise SystemExit(f"{nombre.strip()} no coincide con su huella: el paquete esta danado o lo cambiaron.")
    return "huellas verificadas"


def restringir(ruta):
    """Que solo tu usuario lea las llaves."""
    if os.name == "nt":
        subprocess.run(["icacls", str(ruta), "/inheritance:r", "/grant:r", f"{os.environ.get('USERNAME', '')}:F"],
                       capture_output=True, check=False)
    else:
        os.chmod(ruta, 0o600)


def bajar(servidor, codigo, destino):
    sys.path.insert(0, str(destino))
    import vincular
    cuerpo = json.dumps({"id": vincular.identificador(codigo)}).encode()
    peticion = urllib.request.Request(servidor.rstrip("/") + "/vincular/reclamar", cuerpo,
                                      {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=25) as r:
            paquete = json.load(r)
    except urllib.error.HTTPError:
        raise SystemExit("El servidor no tiene ese codigo: esta mal escrito, ya se uso o vencio (dura 5 minutos). "
                         "Abre otra vez 'Vincular' en el reloj.")
    except OSError as e:
        raise SystemExit(f"No pude conectar con {servidor}: {e}")
    try:
        return vincular.abrir(codigo, paquete)
    except ValueError:
        raise SystemExit("El codigo no abre el paquete. Revisa que sea el que muestra el reloj ahora.")


def carpetas_de_claude(casa, usar_entorno=True):
    carpetas = [casa / ".claude"]
    carpetas += [c for c in sorted(casa.glob(".claude-*")) if (c / "settings.json").exists()]
    extra = os.environ.get("CLAUDE_CONFIG_DIR") if usar_entorno else None
    if extra and Path(extra) not in carpetas:
        carpetas.append(Path(extra))
    return carpetas


def es_nuestro(grupo):
    return any(m in h.get("command", "") and any(d in h.get("command", "") for d in DUENO)
               for h in grupo.get("hooks", []) for m in MARCAS)


def configurar(carpeta, python, destino, con_permiso, quitar=False):
    archivo = carpeta / "settings.json"
    datos = json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else {}
    hooks = datos.setdefault("hooks", {})
    for evento in list(hooks):
        hooks[evento] = [g for g in hooks[evento] if not es_nuestro(g)]
        if not hooks[evento]:
            del hooks[evento]
    if not quitar:
        py, base = Path(python).as_posix(), Path(destino).as_posix()
        for evento, arg, filtro, extras in EVENTOS:
            grupo = {"hooks": [{"type": "command", "command": f'"{py}" "{base}/hook.py" {arg}', "timeout": 10, **extras}]}
            if filtro:
                grupo["matcher"] = filtro
            hooks.setdefault(evento, []).append(grupo)
        if con_permiso:
            hooks.setdefault("PermissionRequest", []).append(
                {"hooks": [{"type": "command", "command": f'"{py}" "{base}/permiso.py"', "timeout": 90}]})
    if not hooks:
        datos.pop("hooks")
    carpeta.mkdir(parents=True, exist_ok=True)
    if archivo.exists():
        shutil.copy2(archivo, archivo.with_name(f"settings.json.antes-reloj-{time.strftime('%Y%m%d-%H%M%S')}"))
    archivo.write_text(json.dumps(datos, indent=2, ensure_ascii=False), encoding="utf-8")


def preguntar(texto, defecto=""):
    try:
        return input(texto).strip() or defecto
    except EOFError:
        return defecto


def main():
    a = argparse.ArgumentParser(description="Instala o quita Reloj Claude")
    a.add_argument("--quitar", action="store_true")
    a.add_argument("--prueba", help="carpeta temporal: no toca tu instalacion ni tu configuracion de verdad")
    a.add_argument("--codigo")
    a.add_argument("--servidor")
    a.add_argument("--permisos", choices=("si", "no"))
    a.add_argument("--si-a-todo", action="store_true")
    a = a.parse_args()
    casa = Path(a.prueba) / "casa" if a.prueba else Path.home()
    destino = Path(a.prueba) / "RelojClaude" if a.prueba else Path(os.environ.get("LOCALAPPDATA", str(casa))) / "RelojClaude"

    print("\n=== Reloj Claude ===\n")
    if a.quitar:
        for c in carpetas_de_claude(casa, not a.prueba):
            if (c / "settings.json").exists():
                configurar(c, sys.executable, destino, False, quitar=True)
                print("Quitados los avisos de", c / "settings.json", "(hay copia de respaldo al lado)")
        if destino.exists() and (a.si_a_todo or preguntar(f"¿Borrar la carpeta {destino}? (s/n) ", "n").lower() == "s"):
            shutil.rmtree(destino, ignore_errors=True)
            print("Carpeta borrada." if not destino.exists() else "Algo sigue en uso: reinicia la PC y borra la carpeta.")
        return

    origen = fuente()
    print("Archivos:", verificar(origen))
    destino.mkdir(parents=True, exist_ok=True)
    for nombre in ARCHIVOS:
        shutil.copy2(origen / nombre, destino / nombre)
    print("Copiados a", destino)

    servidor = a.servidor
    if not servidor and (AQUI / "servidor.txt").exists():
        servidor = (AQUI / "servidor.txt").read_text(encoding="utf-8").strip()
    if not servidor:
        print("En el reloj: app Claude, toca la mascota de arriba (abre 'Vincular una PC').")
        print("Ahi aparece la direccion del servidor y un codigo de 12 letras.")
        servidor = preguntar("Direccion del servidor (la que sale en el reloj): ")
    if not servidor.startswith("http"):
        servidor = "https://" + servidor
    codigo = a.codigo or preguntar("Codigo de 12 letras: ")
    datos = bajar(servidor, codigo, destino)
    for nombre, valor in (("vps.txt", datos["url"]), ("clave.txt", datos["clave"]), ("firma.txt", datos["firma"])):
        (destino / nombre).write_text(valor, encoding="utf-8")
        restringir(destino / nombre)
    print("Vinculada: se guardaron la direccion, la clave y la firma.")

    try:
        peticion = urllib.request.Request(datos["url"] + "/estado", headers={"X-Clave": datos["clave"]})
        urllib.request.urlopen(peticion, timeout=20).read()
        print("Conexion con el servidor: bien.")
    except OSError as e:
        print("Aviso: no pude probar la conexion:", e)

    permiso = a.permisos
    if not permiso:
        print("\nOpcional: que el reloj conteste Si / No a los permisos de Claude Code en ESTA PC.")
        print("Lo peligroso (borrar, git push, ssh, claves) nunca se puede aprobar desde el reloj.")
        permiso = "si" if preguntar("¿Activarlo? (s/n) ", "n").lower() == "s" else "no"
    for c in carpetas_de_claude(casa, not a.prueba):
        configurar(c, sys.executable, destino, permiso == "si")
        print("Avisos puestos en", c / "settings.json", "(respaldo al lado)")
    print("\nListo. Abre una sesion NUEVA de Claude Code (las que ya estaban abiertas no lo ven).")
    print("En el reloj toca 'Avisame' para recibir los avisos. Para quitarlo todo: Desinstalar.cmd")


if __name__ == "__main__":
    main()

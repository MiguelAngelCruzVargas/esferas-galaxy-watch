"""Instalador de Reloj Claude (Windows, Mac y Linux): conecta Claude Code con tu reloj.

Que hace (todo se lee aqui, no hay programas ocultos):
  1. Copia los archivos de Python (carpeta archivos/) a la carpeta de programas de tu usuario:
       Windows %LOCALAPPDATA%\\RelojClaude   Mac ~/Library/Application Support/RelojClaude
       Linux   ~/.local/share/RelojClaude
  2. Te pide el codigo que muestra el reloj y baja de tu servidor la direccion, la clave y la firma,
     cifradas con ese codigo. Quedan solo en esa carpeta, legibles solo por tu usuario.
  3. Pone los avisos de Claude Code en su configuracion (con copia de respaldo). Dejar que el reloj conteste
     los permisos Si/No es una pregunta aparte.

Se abre con ventana (interfaz.py, tkinter). Si la maquina no tiene pantalla o tkinter, sigue en modo texto.
Para quitarlo todo: boton "Quitar de esta PC" o  python instalar.py --quitar.
Solo usa la libreria estandar de Python."""
import argparse
import hashlib
import json
import os
import shutil
import socket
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

PASOS = [("revisar", "Revisando que el paquete esté completo"),
         ("copiar", "Copiando el programa"),
         ("vincular", "Abriendo el paquete que mandó tu reloj"),
         ("llaves", "Guardando las llaves, solo para tu usuario"),
         ("probar", "Probando la conexión con el servidor"),
         ("claude", "Poniendo los avisos en Claude Code")]
PASOS_QUITAR = [("avisar", "Avisando a tu reloj que esta PC se va"),
                ("claude", "Quitando los avisos de Claude Code"),
                ("borrar", "Borrando el programa de esta PC")]


class Fallo(Exception):
    """Algo que el usuario puede entender y arreglar: el mensaje se le muestra tal cual."""


def nada(*_):
    pass


def sistema():
    return {"nt": "Windows"}.get(os.name) or ("Mac" if sys.platform == "darwin" else "Linux")


def carpeta_programa(casa):
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA", str(casa)))
    elif sys.platform == "darwin":
        base = casa / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or casa / ".local" / "share")
    return base / "RelojClaude"


def rutas(prueba=None):
    """(carpeta personal, carpeta del programa). Con 'prueba' todo queda dentro de esa carpeta."""
    if prueba:
        return Path(prueba) / "casa", Path(prueba) / "RelojClaude"
    casa = Path.home()
    return casa, carpeta_programa(casa)


def python_para_avisos():
    """El Python que ejecutaran los avisos. Si el instalador se abrio sin consola (pythonw), los avisos
    necesitan el normal: el permiso Si/No contesta por la salida estandar."""
    actual = Path(sys.executable)
    if actual.name.lower() == "pythonw.exe" and actual.with_name("python.exe").exists():
        return actual.with_name("python.exe")
    return actual


def fuente():
    """Donde estan los archivos: junto al instalador (paquete) o en claude-reloj (repositorio)."""
    for c in (AQUI / "archivos", AQUI.parent / "claude-reloj"):
        if all((c / a).exists() for a in ARCHIVOS):
            return c
    raise Fallo("Faltan archivos del programa. Usa el paquete completo (RelojClaude-Instalador.zip).")


def verificar(origen):
    lista = origen / "SHA256SUMS.txt"
    if not lista.exists():
        return "sin lista de huellas (se corre desde el repositorio)"
    for linea in lista.read_text(encoding="utf-8").splitlines():
        huella, nombre = linea.split(None, 1)
        real = hashlib.sha256((origen / nombre.strip().lstrip("*")).read_bytes()).hexdigest()
        if real != huella:
            raise Fallo(f"{nombre.strip()} no coincide con su huella: el paquete está dañado o lo cambiaron.")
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
    if len(vincular.normalizar(codigo)) != 12:
        raise Fallo("El código tiene 12 letras y números (sin 0, O, 1, I ni L). Revisa lo que muestra el reloj.")
    cuerpo = json.dumps({"id": vincular.identificador(codigo)}).encode()
    peticion = urllib.request.Request(servidor.rstrip("/") + "/vincular/reclamar", cuerpo,
                                      {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(peticion, timeout=25) as r:
            paquete = json.load(r)
    except urllib.error.HTTPError:
        raise Fallo("El servidor no tiene ese código: está mal escrito, ya se usó o venció (dura 5 minutos). "
                    "Abre otra vez «Vincular» en el reloj.")
    except (OSError, ValueError) as e:
        raise Fallo(f"No pude conectar con {servidor}. Revisa la dirección y tu internet. ({e})")
    try:
        return vincular.abrir(codigo, paquete)
    except (ValueError, KeyError):
        raise Fallo("El código no abre el paquete. Revisa que sea el que muestra el reloj ahora.")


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
    try:
        datos = json.loads(archivo.read_text(encoding="utf-8")) if archivo.exists() else {}
    except ValueError:
        raise Fallo(f"{archivo} no es un JSON válido; no lo toqué. Arréglalo o bórralo y vuelve a intentar.")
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


def decir_hola(url, clave):
    """Prueba la conexion y le dice al reloj como se llama esta PC (para la lista de «PCs vinculadas»)."""
    cabeceras = {"X-Clave": clave, "Content-Type": "application/json"}
    try:
        nombre = socket.gethostname()[:24]
        urllib.request.urlopen(urllib.request.Request(
            url + "/pc/hola", json.dumps({"nombre": nombre}).encode(), cabeceras), timeout=20).read()
    except urllib.error.HTTPError:   # un servidor anterior no tiene esa ruta: basta con ver que contesta
        urllib.request.urlopen(urllib.request.Request(url + "/estado", headers={"X-Clave": clave}), timeout=20).read()


def dar_de_baja(destino, log=nada):
    """Antes de borrar: le dice al servidor que esta PC se va, para que su clave deje de servir."""
    try:
        url = (destino / "vps.txt").read_text(encoding="utf-8").strip()
        clave = (destino / "clave.txt").read_text(encoding="utf-8").strip()
        urllib.request.urlopen(urllib.request.Request(
            url + "/pc/baja", b"{}", {"X-Clave": clave, "Content-Type": "application/json"}), timeout=8).read()
        log("El reloj ya sabe que esta PC se fue.")
    except (OSError, ValueError):
        log("No pude avisar al servidor (sin internet o ya estaba quitada). Quítala también desde el reloj.")


def instalar(servidor, codigo, permiso, casa, destino, usar_entorno=True, paso=nada, log=nada):
    """Hace toda la instalacion. 'paso(clave)' avisa en que paso va; 'log(texto)' son detalles.
    Devuelve un resumen. Lanza Fallo con un mensaje claro si algo sale mal."""
    servidor = (servidor or "").strip()
    if not servidor:
        raise Fallo("Falta la dirección del servidor (la que sale en el reloj).")
    if not servidor.startswith("http"):
        servidor = "https://" + servidor
    paso("revisar")
    origen = fuente()
    log("Archivos: " + verificar(origen))
    paso("copiar")
    try:
        destino.mkdir(parents=True, exist_ok=True)
        for nombre in ARCHIVOS:
            shutil.copy2(origen / nombre, destino / nombre)
    except OSError as e:
        raise Fallo(f"No pude copiar el programa a {destino}: {e}")
    log(f"Copiados a {destino}")
    paso("vincular")
    datos = bajar(servidor, codigo, destino)
    paso("llaves")
    try:
        for nombre, valor in (("vps.txt", datos["url"]), ("clave.txt", datos["clave"]), ("firma.txt", datos["firma"])):
            (destino / nombre).write_text(valor, encoding="utf-8")
            restringir(destino / nombre)
    except (OSError, KeyError) as e:
        raise Fallo(f"No pude guardar las llaves: {e}")
    paso("probar")
    avisos = []
    try:
        decir_hola(datos["url"], datos["clave"])
        log("Conexión con el servidor: bien.")
    except OSError as e:
        avisos.append(f"No pude probar la conexión ahora ({e}). Se vuelve a intentar sola cuando uses Claude Code.")
    paso("claude")
    configuradas = []
    for c in carpetas_de_claude(casa, usar_entorno):
        configurar(c, python_para_avisos(), destino, permiso == "si")
        configuradas.append(c / "settings.json")
    return {"destino": destino, "configuradas": configuradas, "avisos": avisos, "permiso": permiso == "si"}


def quitar(casa, destino, usar_entorno=True, paso=nada, log=nada):
    paso("avisar")
    dar_de_baja(destino, log)
    paso("claude")
    configuradas = []
    for c in carpetas_de_claude(casa, usar_entorno):
        if (c / "settings.json").exists():
            configurar(c, sys.executable, destino, False, quitar=True)
            configuradas.append(c / "settings.json")
            log(f"Quitados los avisos de {c / 'settings.json'} (hay copia de respaldo al lado)")
    paso("borrar")
    if destino.exists():
        shutil.rmtree(destino, ignore_errors=True)
    return {"configuradas": configuradas, "borrada": not destino.exists()}


# ---------------------------------------------------------------- modo texto (sin pantalla)
def preguntar(texto, defecto=""):
    try:
        return input(texto).strip() or defecto
    except EOFError:
        return defecto


def modo_texto(a, casa, destino):
    usar_entorno = not a.prueba

    def paso(lista):
        orden = [c for c, _ in lista]
        nombres = dict(lista)
        return lambda clave: print(f"[{orden.index(clave) + 1}/{len(orden)}] {nombres[clave]}...")

    print("\n=== Reloj Claude ===\n")
    try:
        if a.quitar:
            if not (a.si_a_todo or preguntar(f"¿Quitar los avisos y borrar {destino}? (s/n) ", "n").lower() == "s"):
                return 1
            r = quitar(casa, destino, usar_entorno, paso(PASOS_QUITAR), print)
            print("Listo." if r["borrada"] else f"Algo sigue en uso: reinicia y borra {destino} a mano.")
            return 0
        servidor = a.servidor
        if not servidor and (AQUI / "servidor.txt").exists():
            servidor = (AQUI / "servidor.txt").read_text(encoding="utf-8").strip()
        if not servidor:
            print("En el reloj: app Claude, toca la mascota de arriba (abre «Vincular una PC»).")
            print("Ahí aparece un código de 12 letras (y la dirección del servidor).")
            servidor = preguntar("Dirección del servidor: ")
        codigo = a.codigo or preguntar("Código de 12 letras: ")
        permiso = a.permisos
        if not permiso:
            print("\nOpcional: que el reloj conteste Sí / No a los permisos de Claude Code en ESTA PC.")
            print("Lo peligroso (borrar, git push, ssh, claves) nunca se puede aprobar desde el reloj.")
            permiso = "si" if preguntar("¿Activarlo? (s/n) ", "n").lower() == "s" else "no"
        r = instalar(servidor, codigo, permiso, casa, destino, usar_entorno, paso(PASOS), print)
    except Fallo as e:
        print("\nNo se pudo:", e)
        return 1
    for aviso in r["avisos"]:
        print("Aviso:", aviso)
    for c in r["configuradas"]:
        print("Avisos puestos en", c, "(respaldo al lado)")
    print("\nListo. Abre una sesión NUEVA de Claude Code (las que ya estaban abiertas no lo ven).")
    print("En el reloj toca «Avísame» para recibir los avisos.")
    return 0


def main():
    a = argparse.ArgumentParser(description="Instala o quita Reloj Claude")
    a.add_argument("--quitar", action="store_true", help="quita los avisos y borra el programa")
    a.add_argument("--prueba", help="carpeta temporal: no toca tu instalacion ni tu configuracion de verdad")
    a.add_argument("--texto", action="store_true", help="sin ventana, todo en la terminal")
    a.add_argument("--codigo")
    a.add_argument("--servidor")
    a.add_argument("--permisos", choices=("si", "no"))
    a.add_argument("--si-a-todo", action="store_true")
    a = a.parse_args()
    casa, destino = rutas(a.prueba)

    # con ventana salvo que se pida texto o se den datos para hacerlo sin preguntar
    if not (a.texto or a.codigo or (a.quitar and a.si_a_todo)):
        try:
            import interfaz
        except ImportError as e:
            interfaz = None
            print(f"Falta un componente para la ventana ({e}). Sigo en la terminal.")
            if sistema() == "Linux":
                print("En Linux se arregla con:  sudo apt install python3-tk   (o el equivalente de tu distro)")
        if interfaz:
            try:
                return interfaz.lanzar(sys.modules[__name__], a, casa, destino)
            except interfaz.SinPantalla as e:
                print(f"No pude abrir la ventana ({e}). Sigo en la terminal.")
    return modo_texto(a, casa, destino)


if __name__ == "__main__":
    sys.exit(main())

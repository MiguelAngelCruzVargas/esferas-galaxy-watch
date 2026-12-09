"""Hook PermissionRequest de Claude Code: contestar "si / no" desde el reloj.

Solo espera al reloj si tocaste "Avisame"; si no, no estorba y la PC pregunta como siempre.
La respuesta viene firmada por el reloj con firma.txt, que NO esta en el VPS: el VPS la transporta
pero no puede inventarla ni cambiar lo que aprobaste. Ante cualquier fallo no decide nada."""
import hashlib
import hmac
import json
import re
import sys
import urllib.request
import uuid
from pathlib import Path

AQUI = Path(__file__).parent
CABE = 300  # si el comando no cabe entero en el reloj, no se puede aprobar desde ahi
ESPERA = 75
PELIGRO = re.compile(
    r"\b(rm|rmdir|del|erase|rd|format|mkfs\S*|dd|truncate|delete|drop|ssh|scp|sftp|rsync|curl|wget|iwr|irm|"
    r"invoke-\w+|iex|eval|base64|shutdown|restart-computer|stop-\w+|remove-\w+|set-\w+|new-\w+|move-\w+|"
    r"copy-\w+|out-file|taskkill|kill|reg|regedit|chmod|chown|icacls|takeown|sudo|docker|kubectl|publish|"
    r"deploy|install|uninstall|adb|mv|cp|systemctl|schtasks|net|netsh|powershell|pwsh|cmd)\b"
    r"|\bgit\s+(push|reset|clean|restore|checkout|rebase|commit|merge|branch\s+-d|stash|rm)"
    r"|--force|\s-f\b|>|\$\(|`|\s-enc", re.I)
SENSIBLE = re.compile(r"token|passw|contrase|secret|api[_-]?key|clave|credential|firma|claude-reloj|settings\.json"
                      r"|\.claude|\.env\b|\.pem\b|\.keystore|id_rsa|id_ed|\.ssh", re.I)


def describir(herramienta, entrada, carpeta):
    """Lo que se muestra en el reloj y si desde ahi se puede decir que si."""
    if herramienta in ("Bash", "PowerShell"):
        comando = str(entrada.get("command", "")).strip()
        if SENSIBLE.search(comando):
            return f"{herramienta}: toca datos sensibles, míralo en la PC", False
        if len(comando) > CABE:
            return f"{herramienta}: {comando[:CABE - 20]}…", False
        return f"{herramienta}: {comando}", bool(comando) and not PELIGRO.search(comando)
    if herramienta in ("Edit", "Write"):
        ruta = Path(str(entrada.get("file_path", "")))
        dentro = bool(carpeta) and Path(carpeta) in ruta.parents and ".." not in ruta.parts
        verbo = "Editar" if herramienta == "Edit" else "Escribir"
        return f"{verbo}: {ruta.name}", dentro and not SENSIBLE.search(str(ruta))
    return f"{herramienta}: contéstalo en la PC", False


def firmar(secreto, pedido, decision, detalle):
    mensaje = f"{pedido}|{decision}|{hashlib.sha256(detalle.encode('utf-8')).hexdigest()}"
    return hmac.new(secreto.encode(), mensaje.encode(), hashlib.sha256).hexdigest()


def decidir(respuesta, secreto, pedido, detalle, puede_si):
    """La salida para Claude Code, o None si no hay una respuesta valida del reloj."""
    decision = respuesta.get("decision")
    if decision not in ("si", "no") or (decision == "si" and not puede_si):
        return None
    if not hmac.compare_digest(str(respuesta.get("firma", "")), firmar(secreto, pedido, decision, detalle)):
        return None
    orden = {"behavior": "allow"} if decision == "si" else {"behavior": "deny", "message": "Rechazado desde el reloj"}
    return {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": orden}}


def leer(nombre):
    return (AQUI / nombre).read_text(encoding="utf-8").strip()


def main():
    datos = json.load(sys.stdin)
    url, clave, secreto = leer("vps.txt"), leer("clave.txt"), leer("firma.txt")
    if not url.startswith("https://"):
        return
    carpeta = datos.get("cwd", "")
    detalle, puede_si = describir(datos.get("tool_name", ""), datos.get("tool_input") or {}, carpeta)
    pedido = uuid.uuid4().hex
    cuerpo = json.dumps({"id": pedido, "proyecto": Path(carpeta).name[:40], "detalle": detalle, "si": puede_si})
    peticion = urllib.request.Request(url + "/permiso", cuerpo.encode(),
                                      {"X-Clave": clave, "Content-Type": "application/json"})
    with urllib.request.urlopen(peticion, timeout=ESPERA) as r:
        salida = decidir(json.load(r), secreto, pedido, detalle, puede_si)
    if salida:
        print(json.dumps(salida))


if __name__ == "__main__":
    if sys.argv[1:] == ["probar"]:
        c = "C:/p"
        assert describir("Bash", {"command": "git status"}, c) == ("Bash: git status", True)
        assert describir("Bash", {"command": "npm test"}, c)[1]
        for malo in ("rm -rf build", "git push origin main", "ssh root@x", "echo hola > a.txt", "pip install x",
                     "Remove-Item a -Recurse", "cat .env", "type claude-reloj\\firma.txt", "x" * 400):
            assert not describir("Bash", {"command": malo}, c)[1], malo
        assert describir("Edit", {"file_path": "C:/p/app/a.py"}, c) == ("Editar: a.py", True)
        assert not describir("Edit", {"file_path": "C:/otro/a.py"}, c)[1]
        assert not describir("Write", {"file_path": "C:/p/.env"}, c)[1]
        assert not describir("WebFetch", {}, c)[1]
        f = firmar("s", "1", "si", "Bash: git status")
        assert decidir({"decision": "si", "firma": f}, "s", "1", "Bash: git status", True)
        assert not decidir({"decision": "si", "firma": f}, "s", "1", "Bash: otra cosa", True)   # cambiaron lo mostrado
        assert not decidir({"decision": "si", "firma": f}, "s", "2", "Bash: git status", True)  # respuesta vieja
        assert not decidir({"decision": "si", "firma": "x"}, "s", "1", "Bash: git status", True)
        assert not decidir({"decision": "si", "firma": f}, "s", "1", "Bash: git status", False)
        print("permisos ok")
    else:
        try:
            main()
        except Exception:
            pass  # sin respuesta no se decide: la PC pregunta como siempre

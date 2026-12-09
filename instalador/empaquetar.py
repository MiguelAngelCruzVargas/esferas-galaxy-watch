"""Arma RelojClaude-Instalador.zip para llevarlo a otra PC con Windows, Mac o Linux (USB, tu nube, lo que prefieras).

    python empaquetar.py                 paquete sin direccion de servidor (te la pide)
    python empaquetar.py --con-servidor  incluye TU direccion de servidor para no teclearla (paquete personal)

Los archivos van como texto, sin .exe, y con una lista de huellas SHA-256 que el instalador comprueba.
El paquete NO lleva claves: esas viajan cifradas desde el reloj con el codigo de vinculacion."""
import hashlib
import sys
import time
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from instalar import ARCHIVOS  # noqa: E402

origen = AQUI.parent / "claude-reloj"
destino = AQUI / "dist"
destino.mkdir(exist_ok=True)
zip_ruta = destino / "RelojClaude-Instalador.zip"
huellas = "".join(f"{hashlib.sha256((origen / a).read_bytes()).hexdigest()}  {a}\n" for a in ARCHIVOS)
with zipfile.ZipFile(zip_ruta, "w", zipfile.ZIP_DEFLATED) as z:
    for nombre in ("instalar.py", "interfaz.py", "Instalar.cmd", "Desinstalar.cmd", "Instalar.command",
                   "instalar.sh", "LEEME.txt"):
        texto = (AQUI / nombre).read_bytes().replace(b"\r\n", b"\n")
        if nombre.endswith(".cmd"):          # los .cmd de Windows necesitan CRLF
            texto = texto.replace(b"\n", b"\r\n")
        info = zipfile.ZipInfo(nombre, time.localtime()[:6])
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = (0o755 if nombre.endswith((".sh", ".command")) else 0o644) << 16   # Mac/Linux: ejecutable
        z.writestr(info, texto)
    for a in ARCHIVOS:
        z.write(origen / a, f"archivos/{a}")
    z.writestr("archivos/SHA256SUMS.txt", huellas)
    if "--con-servidor" in sys.argv:
        z.writestr("servidor.txt", (origen / "vps.txt").read_text(encoding="utf-8").strip())
print(zip_ruta)
print("SHA-256 del paquete:", hashlib.sha256(zip_ruta.read_bytes()).hexdigest())

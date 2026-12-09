"""Dibuja el QR que abre la pagina de conexion en el celular (lo usa herramientas\\compilar.ps1).
El QR lleva la clave del reloj dentro, por eso la imagen no se sube a git."""
import sys
from pathlib import Path

import segno

AQUI = Path(__file__).parent
url = (AQUI / "vps.txt").read_text(encoding="utf-8").strip() + "/llave#" + (AQUI / "clave.txt").read_text(encoding="utf-8").strip()
destino = AQUI.parent / "herramientas" / "res" / "drawable" / "qr_llave.png"
segno.make(url, error="l", micro=False).save(str(destino), scale=9, border=2, dark="#000000", light="#ffffff")
print("QR listo:", destino.name, file=sys.stderr)

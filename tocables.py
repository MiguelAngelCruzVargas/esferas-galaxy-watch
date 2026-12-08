"""Vuelve tocables bateria, pulso y pasos, y pone la bateria en rojo bajo 20%.
Se aplica una sola vez sobre un XML recien generado."""
import re
from pathlib import Path

SALUD = "com.samsung.android.wear.shealth/com.samsung.android.wear.shealth.app."
DESTINO = {"bateria": "BATTERY_STATUS",
           "pulso": "HEALTH_HEART_RATE",
           "pasos": # Samsung no deja abrir su pantalla de pasos; se abre la portada de Health
           SALUD + "home.HomeActivity"}
OCULTO = '<Variant mode="AMBIENT" target="alpha" value="0" />'
ROJO = "#FF5252"
BAJA = "[BATTERY_PERCENT] &lt; 20"
# arriba y alto de la zona tocable; no baja de 330 para no chocar con la franja del menu
ZONA = {"caratula": (256, 58), "caratula-claude": (278, 50), "caratula-gemini": (280, 50), "caratula-chatgpt": (278, 50)}

def con_alfa(parte, valor):
    abre = re.match(r"\s*<PartText[^>]*>", parte).group(0)
    return parte.replace(abre, abre + f'<Transform target="alpha" value="{valor}" />', 1)

def aplicar(carpetas):
  for carpeta in carpetas:
    gy, gh = ZONA[carpeta]
    p = Path(__file__).parent / carpeta / "res/raw/watchface.xml"
    s = p.read_text(encoding="utf-8")
    for nombre, destino in DESTINO.items():
        m = re.search(rf'<PartText x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)" name="{nombre}">.*?</PartText>', s, re.S)
        x, y, w, h = map(int, m.groups())
        parte = m.group(0).replace(OCULTO, "").replace(f'x="{x}" y="{y}"', f'x="0" y="{y - gy}"', 1)
        if nombre == "bateria":
            normal = con_alfa(parte, f"{BAJA} ? 0 : 255")
            roja = re.sub(r'color="#[0-9A-Fa-f]+"', f'color="{ROJO}"', con_alfa(parte, f"{BAJA} ? 255 : 0"))
            parte = normal + "\n            " + roja.replace('name="bateria"', 'name="bateriaBaja"')
        grupo = (f'<Group x="{x}" y="{gy}" width="{w}" height="{gh}" name="toca_{nombre}">\n'
                 f'            <Launch target="{destino}" />\n            {OCULTO}\n            {parte}\n        </Group>')
        s = s[:m.start()] + grupo + s[m.end():]
    p.write_text(s, encoding="utf-8")

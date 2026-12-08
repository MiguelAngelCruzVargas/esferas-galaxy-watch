"""Los seis diseños de hora de las caratulas del dragon.

Se escogen en el reloj: mantener presionada la caratula, Personalizar.
Cada diseño trae su hora, fecha y datos; el dragon va en medio.
"""
import math
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from tocables import DESTINO as TOCAR

RAIZ = Path(__file__).parent
FUENTES = RAIZ / "fuentes"
LETRAS = {"pirata": "PirataOne", "cinzel": "CinzelDecorativa", "metal": "MetalMania", "rocker": "NewRocker"}
NOMBRES = ["Hora detrás del dragón", "Oro antiguo", "Acero azul", "Aro de batería y pasos", "Agujas",
           "Grande a un lado"]
NEGRO = [(0, 0, 0), (0, 0, 0)]

# nombre: letra, tamaño, relleno de arriba abajo, filo, resplandor, grosor del contorno
CIFRAS = {
    "detras": ("pirata", 178, [(58, 118, 200), (40, 40, 110), (120, 20, 40), (190, 40, 30)],
               [(150, 190, 240), (200, 80, 80)], [(10, 30, 90), (90, 0, 10)], 3),
    "oro": ("cinzel", 66, [(255, 236, 180), (214, 166, 80), (140, 96, 36)], [(255, 250, 220), (190, 140, 60)],
            NEGRO, 2),
    "acero": ("metal", 96, [(226, 238, 250), (120, 160, 200), (34, 54, 90)], [(255, 255, 255), (90, 130, 180)],
              [(0, 40, 90), (0, 10, 40)], 3),
    "hueso": ("pirata", 94, [(240, 232, 214), (206, 192, 168)], [(255, 250, 236), (180, 160, 130)], NEGRO, 3),
    "ladoh": ("rocker", 112, [(250, 244, 230), (190, 170, 140)], [(255, 250, 236), (190, 170, 140)], NEGRO, 3),
    "ladom": ("rocker", 112, [(255, 150, 60), (160, 30, 16)], [(255, 220, 170), (170, 40, 20)], NEGRO, 3),
}


def letra(nombre, tam):
    return ImageFont.truetype(str(FUENTES / f"{LETRAS[nombre]}.ttf"), tam)


def glifo(c, estilo):
    """Una cifra (se dibuja al triple y se reduce) con degradado, filo, contorno negro y resplandor."""
    tipo, tam, paradas, borde, halo, contorno = CIFRAS[estilo]
    k = 3
    f = letra(tipo, tam * k)
    _, arriba, _, abajo = f.getbbox("0123456789")
    pad = 7 * k
    ancho = (int(f.getlength(c)) + pad) // k * k
    alto = (abajo - arriba + 2 * pad) // k * k
    m = Image.new("L", (ancho, alto), 0)
    x = (ancho - f.getlength(c)) / 2
    ImageDraw.Draw(m).text((x, pad - arriba), c, font=f, fill=255)
    t = np.clip((np.arange(alto) - pad) / (alto - 2 * pad), 0, 1)

    def degradado(colores):
        pos = np.linspace(0, 1, len(colores))
        col = np.stack([np.interp(t, pos, [p[i] for p in colores]) for i in range(3)], axis=1)
        return Image.fromarray(np.repeat(col[:, None, :], ancho, axis=1).astype(np.uint8)).convert("RGBA")

    img = Image.new("RGBA", m.size, (0, 0, 0, 0))
    luz = degradado(halo)
    luz.putalpha(m.filter(ImageFilter.GaussianBlur(4 * k)).point(lambda v: min(255, int(v * 1.4))))
    img.alpha_composite(luz)
    negro = Image.new("RGBA", m.size, (0, 0, 0, 255))
    negro.putalpha(m.filter(ImageFilter.MaxFilter(contorno * k // 2 * 2 + 1)))
    img.alpha_composite(negro)
    relleno = degradado(paradas)
    relleno.putalpha(m)
    img.alpha_composite(relleno)
    filo = degradado(borde)
    dentro = m.filter(ImageFilter.MinFilter(k + 2))
    filo.putalpha(Image.fromarray(np.clip(np.array(m, int) - np.array(dentro, int), 0, 255).astype(np.uint8)))
    img.alpha_composite(filo)
    return img.resize((ancho // k, alto // k), Image.LANCZOS)


def tira(texto, estilo):
    piezas = [glifo(c, estilo) for c in texto]
    img = Image.new("RGBA", (sum(p.width for p in piezas), piezas[0].height), (0, 0, 0, 0))
    x = 0
    for p in piezas:
        img.alpha_composite(p, (x, 0))
        x += p.width
    return img


# ------------------------------------------------------------------ piezas dibujadas
def marcas(con_numeros):
    """Bisel de escamas; con numeros romanos para las agujas (el VI es el boton apps)."""
    img = Image.new("RGBA", (450, 450), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(60):
        if con_numeros and i % 15 == 0:
            continue
        a = math.radians(i * 6 - 90)
        r0 = 206 if i % 5 == 0 else 214
        d.line((225 + r0 * math.cos(a), 225 + r0 * math.sin(a), 225 + 221 * math.cos(a), 225 + 221 * math.sin(a)),
               fill=(112, 90, 62, 255), width=3 if i % 5 == 0 else 2)
    if con_numeros:
        for t, x, y in (("XII", 225, 30), ("III", 416, 225), ("IX", 34, 225)):
            d.text((x, y), t, font=letra("cinzel", 28), fill=(212, 172, 96), anchor="mm", stroke_width=3,
                   stroke_fill=(0, 0, 0))
    return img


def adorno():
    img = Image.new("RGBA", (260, 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for x0, x1 in ((1, 82), (178, 259)):
        d.line((x0, 8, x1, 8), fill=(150, 112, 54), width=2)
    d.polygon([(130, 1), (138, 8), (130, 15), (122, 8)], fill=(214, 166, 80))
    return img


def aguja(largo, ancho, color, filo):
    """Hoja apuntando a las 12; el eje queda a `largo` de la punta."""
    k = 3
    w, h = (ancho + 3) * 2, largo + 28
    img = Image.new("RGBA", (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = w / 2

    def p(l, lado):
        return (c + lado) * k, (largo - l) * k

    d.polygon([p(-26, 0), p(-12, ancho * 0.7), p(10, ancho * 0.45), p(largo * 0.62, ancho), p(largo, 0),
               p(largo * 0.62, -ancho), p(10, -ancho * 0.45), p(-12, -ancho * 0.7)], fill=color, outline=(0, 0, 0),
              width=k * 2)
    d.line([p(12, 0), p(largo - 10, 0)], fill=filo, width=2 * k)
    return img.resize((w, h), Image.LANCZOS)


HORARIO = (118, 12, (186, 44, 30), (255, 160, 90))
MINUTERO = (176, 9, (54, 110, 200), (170, 214, 255))


def eje():
    img = Image.new("RGBA", (26, 26), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((1, 1, 24, 24), fill=(212, 172, 96), outline=(0, 0, 0), width=3)
    d.ellipse((8, 8, 17, 17), fill=(60, 20, 10))
    return img


def preparar(proyecto):
    """Escribe en el proyecto las imagenes, letras y textos que usan los diseños."""
    res = proyecto / "res/drawable-nodpi"
    for carpeta in ("res/drawable-nodpi", "res/font", "res/values", "res/xml"):
        (proyecto / carpeta).mkdir(parents=True, exist_ok=True)
    for nombre, archivo in LETRAS.items():
        shutil.copy(FUENTES / f"{archivo}.ttf", proyecto / "res/font" / f"{nombre}.ttf")
    medidas = {}
    for estilo in CIFRAS:
        piezas = []
        for i, c in enumerate("0123456789:"):
            img = glifo(c, estilo)
            img.save(res / f"{estilo}{i}.png", optimize=True)
            piezas.append(img.size)
        medidas[estilo] = piezas
    marcas(False).save(res / "bisel.png", optimize=True)
    marcas(True).save(res / "esfera_romana.png", optimize=True)
    adorno().save(res / "adorno.png")
    aguja(*HORARIO).save(res / "aguja_hora.png")
    aguja(*MINUTERO).save(res / "aguja_min.png")
    eje().save(res / "eje.png")
    textos = "".join(f'\n    <string name="diseno_{i}">{n}</string>' for i, n in enumerate(NOMBRES))
    (proyecto / "res/values/strings.xml").write_text(
        f'<resources>\n    <string name="diseno_titulo">Diseño de la hora</string>{textos}\n</resources>\n',
        encoding="utf-8")
    info = (RAIZ / "caratula-claude/res/xml/watch_face_info.xml").read_text(encoding="utf-8")
    (proyecto / "res/xml/watch_face_info.xml").write_text(
        info.replace('<Editable value="false" />', '<Editable value="true" />'), encoding="utf-8")
    return medidas


def cabecera(medidas):
    """UserConfigurations y BitmapFonts para el XML de la caratula."""
    opciones = "".join(f'<ListOption id="{i}" displayName="diseno_{i}" />' for i in range(len(NOMBRES)))
    fuentes = ""
    for estilo, piezas in medidas.items():
        letras = "".join(f'<Character name="{c}" resource="{estilo}{i}" width="{piezas[i][0]}" height="{piezas[i][1]}" />'
                         for i, c in enumerate("0123456789:"))
        fuentes += f'<BitmapFont name="{estilo}">{letras}</BitmapFont>'
    return ('    <UserConfigurations><ListConfiguration id="diseno" displayName="diseno_titulo" defaultValue="0">'
            f'{opciones}</ListConfiguration></UserConfigurations>\n    <BitmapFonts>{fuentes}</BitmapFonts>\n')


# ------------------------------------------------------------------ XML
AMBIENTE_NO = '<Variant mode="AMBIENT" target="alpha" value="0" />'


def caja(nombre, x, y, w, h, interior, extra=""):
    return f'<Group x="{x}" y="{y}" width="{w}" height="{h}" name="{nombre}">{extra}{interior}</Group>'


def imagen(recurso, x, y, w, h, extra=""):
    return caja(f"i_{recurso}", x, y, w, h,
                f'<PartImage x="0" y="0" width="{w}" height="{h}"><Image resource="{recurso}" /></PartImage>', extra)


def escrito(w, h, contenido, tam, color, fuente):
    return (f'<PartText x="0" y="0" width="{w}" height="{h}"><Text align="CENTER">'
            f'<Font family="{fuente}" size="{tam}" color="{color}">{contenido}</Font></Text></PartText>')


def cifras(medidas, estilo, formato, cx, cy):
    """Reloj digital centrado en (cx, cy)."""
    alto = medidas[estilo][0][1]
    ancho = 440 if formato == "hh:mm" else 200
    x, y = cx - ancho // 2, cy - alto // 2
    return (f'<DigitalClock x="{x}" y="{y}" width="{ancho}" height="{alto}"><TimeText format="{formato}" '
            f'hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="0" width="{ancho}" height="{alto}">'
            f'<BitmapFont family="{estilo}" size="{alto}" /></TimeText></DigitalClock>')


def fecha(cx, cy, fuente, tam, color, formato="%s %s %s", partes=("DAY_OF_WEEK_S", "DAY", "MONTH_S")):
    parametros = "".join(f'<Parameter expression="[{p}]" />' for p in partes)
    return caja("fecha", cx - 100, cy - 20, 200, 40, '<Launch target="CALENDAR" />' + AMBIENTE_NO
                + escrito(200, 40, f"<Template>{formato}{parametros}</Template>", tam, color, fuente))


def alarma(x, y, w, h):
    return caja("alarma", x, y, w, h, '<Launch target="ALARM" />')


def dato(nombre, x, y, formato, expresion, color, tam=22, fuente="SYNC_TO_DEVICE", pastilla=True):
    def numero(tinta):
        return caja("n", 0, 2, 92, 28, escrito(92, 28, f'<Template>{formato}<Parameter expression="[{expresion}]" />'
                                                        "</Template>", tam, tinta, fuente))

    fondo = ('<PartDraw x="0" y="0" width="92" height="32"><RoundRectangle x="0" y="1" width="92" height="30" '
             'cornerRadiusX="15" cornerRadiusY="15"><Fill color="#B0000000" /></RoundRectangle></PartDraw>'
             ) if pastilla else ""
    if nombre == "bateria":  # roja cuando queda poca
        interior = (f'<Group x="0" y="0" width="92" height="32" name="bien">'
                    '<Transform target="alpha" value="[BATTERY_PERCENT] &gt;= 20 ? 255 : 0" />'
                    f'{numero(color)}</Group><Group x="0" y="0" width="92" height="32" name="mal">'
                    '<Transform target="alpha" value="[BATTERY_PERCENT] &lt; 20 ? 255 : 0" />'
                    f'{numero("#FF4D4D")}</Group>')
    else:
        interior = numero(color)
    return caja(f"toca_{nombre}", x, y, 92, 32, f'<Launch target="{TOCAR[nombre]}" />' + AMBIENTE_NO + fondo + interior)


def fila():
    return (dato("bateria", 79, 362, "⚡%d%%", "BATTERY_PERCENT", "#FFB061")
            + dato("pulso", 179, 362, "♥%d", "HEART_RATE", "#FF7A8A")
            + dato("pasos", 279, 362, "👣%d", "STEP_COUNT", "#E7D3A1"))


def arco(inicio, fin, color, cambio, valor, extra=""):
    return caja("arco", 0, 0, 450, 450,
                f'<PartDraw x="0" y="0" width="450" height="450"><Arc centerX="225" centerY="225" width="408" '
                f'height="408" startAngle="{inicio}" endAngle="{fin}" direction="CLOCKWISE">'
                f'<Stroke color="{color}" thickness="9" cap="ROUND" />'
                f'<Transform target="{cambio}" value="{valor}" /></Arc></PartDraw>', extra)


def manecillas():
    def mano(etiqueta, recurso, medida):
        largo, ancho = medida[0], medida[1]
        w, h = (ancho + 3) * 2, largo + 28
        return (f'<{etiqueta} resource="{recurso}" x="{225 - w // 2}" y="{225 - largo}" width="{w}" height="{h}" '
                f'pivotX="0.5" pivotY="{largo / h:.4f}" />')

    return ('<AnalogClock x="0" y="0" width="450" height="450">' + mano("HourHand", "aguja_hora", HORARIO)
            + mano("MinuteHand", "aguja_min", MINUTERO) + "</AnalogClock>" + imagen("eje", 212, 212, 26, 26))


def escena(medidas, dragon, globo, chico_lado="", fondo="", y_detras=132):
    """Las seis opciones. `dragon` es el XML del dragon, `globo` lo que dice el muñequito.
    `chico_lado` son atributos para encoger el dragon en el diseño de un lado."""
    vivo = caja("vivo", 0, 0, 450, 450, dragon + globo, AMBIENTE_NO)
    opciones = []

    # 1: la hora gigante detras
    opciones.append(
        caja("atras", 0, 0, 450, 450, cifras(medidas, "detras", "hh:mm", 225, y_detras),
             '<Variant mode="AMBIENT" target="alpha" value="150" />')
        + vivo + alarma(90, 55, 270, 90) + fecha(225, 30, "pirata", 28, "#C9B096") + fila())

    # 2: oro antiguo
    opciones.append(
        vivo + cifras(medidas, "oro", "hh:mm", 225, 82) + alarma(105, 52, 240, 66)
        + fecha(225, 34, "cinzel", 21, "#C8A66C") + imagen("adorno", 95, 114, 260, 16, AMBIENTE_NO) + fila())

    # 3: acero azul
    opciones.append(
        vivo + cifras(medidas, "acero", "hh:mm", 225, 84) + alarma(105, 50, 240, 72)
        + fecha(225, 28, "metal", 27, "#96B4D6") + fila())

    # 4: aro de bateria (izquierda) y pasos hasta 6000 (derecha)
    opciones.append(
        vivo + imagen("bisel", 0, 0, 450, 450, AMBIENTE_NO)
        + arco(208, 322, "#D63C22", "endAngle", "208 + 1.14 * [BATTERY_PERCENT]", AMBIENTE_NO)
        + arco(38, 134, "#3080E8", "startAngle", "134 - 96 * ([STEP_COUNT] &lt; 6000 ? [STEP_COUNT] : 6000) / 6000",
               AMBIENTE_NO + '<Transform target="alpha" value="[STEP_COUNT] &gt; 0 ? 255 : 0" />')
        + cifras(medidas, "hueso", "hh:mm", 225, 80) + alarma(105, 48, 240, 66)
        + fecha(225, 24, "pirata", 25, "#C9B096")
        + dato("bateria", 40, 132, "%d%%", "BATTERY_PERCENT", "#FF8A6C", 28, "pirata")
        + dato("pasos", 318, 132, "%d", "STEP_COUNT", "#8CC4FF", 28, "pirata")
        + dato("pulso", 179, 362, "♥%d", "HEART_RATE", "#FF7A8A"))

    # 5: agujas
    opciones.append(
        vivo + imagen("esfera_romana", 0, 0, 450, 450, AMBIENTE_NO) + fecha(225, 104, "cinzel", 21, "#D4AC60")
        + alarma(185, 6, 80, 52) + fila() + manecillas())

    # 6: grande a un lado
    reducido = (f'<Group x="0" y="0" width="450" height="450" name="aLado" {chico_lado}>{dragon}</Group>'
                if chico_lado else dragon)
    opciones.append(
        caja("vivo", 0, 0, 450, 450, reducido, AMBIENTE_NO)
        + cifras(medidas, "ladoh", "hh", 100, 128) + cifras(medidas, "ladom", "mm", 100, 228)
        + alarma(45, 80, 110, 190) + fecha(262, 54, "rocker", 29, "#C4AA8C", "%s %s",
                                          ("DAY_OF_WEEK_F", "DAY")) + fila())

    mundo = caja("mundo", 0, 0, 450, 450, fondo, AMBIENTE_NO) if fondo else ""
    return ('<ListConfiguration id="diseno">'
            + "".join(f'<ListOption id="{i}">{mundo}{o}</ListOption>' for i, o in enumerate(opciones))
            + "</ListConfiguration>")


def previa(dragon, mundo=None, y_detras=132):
    """Miniatura para el selector: el primer diseño."""
    img = mundo.convert("RGBA") if mundo else Image.new("RGBA", (450, 450), (0, 0, 0, 255))
    hora = tira("10:10", "detras")
    img.alpha_composite(hora, (225 - hora.width // 2, y_detras - hora.height // 2))
    img.alpha_composite(dragon)
    return img.convert("RGB")

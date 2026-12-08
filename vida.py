"""Animaciones propias (WEBP en bucle) de las caratulas Claude Code y ChatGPT.

Ejecutado solo, anima la caratula Claude. La de ChatGPT la llama generar_ia.py."""
import math
import re
from pathlib import Path
from xml.dom import minidom

from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = Path(__file__).parent
CORAL, CREMA, NEGRO = (217, 119, 87), (240, 238, 230), (20, 20, 19)
S = 4  # se dibuja 4 veces mas grande y se reduce: movimiento suave


def suave(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def tramo(t, desde, hasta):
    return suave((t - desde) / (hasta - desde))


def guardar(cuadros, ruta, duracion):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    cuadros[0].save(ruta, save_all=True, append_images=cuadros[1:], duration=duracion, loop=0, quality=90, method=4)


def animado(x, y, w, h, recurso):
    return (f'<PartAnimatedImage x="{x}" y="{y}" width="{w}" height="{h}" name="p_{recurso}">'
            '<AnimationController play="ON_VISIBLE" repeat="TRUE" beforePlaying="FIRST_FRAME" '
            f'afterPlaying="FIRST_FRAME" /><AnimatedImage resource="{recurso}" format="WEBP" /></PartAnimatedImage>')


def quieto(x, y, w, h, recurso):
    return f'<PartImage x="{x}" y="{y}" width="{w}" height="{h}"><Image resource="{recurso}" /></PartImage>'


POCA = "([BATTERY_PERCENT] < 20 && ![BATTERY_CHARGING_STATUS])"
CARGANDO = "[BATTERY_CHARGING_STATUS]"
AVISOS = "([UNREAD_NOTIFICATION_COUNT] > 0)"


def segun(casos, defecto):
    """El primer caso que se cumple; solo ese existe (los demas no gastan)."""
    expresiones = "".join(f'<Expression name="c{i}"><![CDATA[{e}]]></Expression>' for i, (e, _) in enumerate(casos))
    comparar = "".join(f'<Compare expression="c{i}">{x}</Compare>' for i, (_, x) in enumerate(casos))
    return f'<Condition><Expressions>{expresiones}</Expressions>{comparar}<Default>{defecto}</Default></Condition>'


def escenas_xml(w, h, rutinas, avisos, triste, carga=None):
    """Triste sin pila (quieto), cargando, con avisos, o una rutina distinta cada 20 segundos."""
    turno = f"(([MINUTE] * 3 + floor([SECOND] / 20)) % {len(rutinas)})"
    casos = [(POCA, quieto(0, 0, w, h, triste))]
    if carga:
        casos.append((CARGANDO, animado(0, 0, w, h, carga)))
    # el sobre se turna con las rutinas: 10 s y 10 s
    casos.append((f"{AVISOS} && (floor([SECOND] / 10) % 2) == 0", animado(0, 0, w, h, avisos)))
    casos += [(f"{turno} == {i}", animado(0, 0, w, h, r)) for i, r in enumerate(rutinas[:-1])]
    return segun(casos, animado(0, 0, w, h, rutinas[-1]))


def asterisco(d, x, y, radio, giro, color, grosor):
    for k in range(4):
        a = giro + k * math.pi / 4
        dx, dy = math.cos(a) * radio, math.sin(a) * radio
        d.line(((x - dx) * S, (y - dy) * S, (x + dx) * S, (y + dy) * S), fill=color, width=int(grosor * S))
        for px, py in ((x - dx, y - dy), (x + dx, y + dy)):
            r = grosor * S / 2
            d.ellipse((px * S - r, py * S - r, px * S + r, py * S + r), fill=color)


# ------------------------------------------------------------------ Claude Code
ANCHO, ALTO, PISO = 300, 106, 96


def mascota(t, simbolos, letra):
    """Un cuadro de la escena en el segundo t (el ciclo dura 8): mira, camina, salta y saluda."""
    img = Image.new("RGBA", (ANCHO * S, ALTO * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # simbolos de codigo que suben a los lados
    for x, base, fase, ch, tono in simbolos:
        edad = (t / 8 * 2 + fase) % 1.0
        alfa = int(190 * math.sin(math.pi * edad))
        d.text(((x + 4 * math.sin(edad * 6 + fase * 9)) * S, (base - 46 * edad) * S), ch, font=letra,
               fill=tono + (alfa,), anchor="mm")

    # camina: centro -> izquierda -> derecha -> centro
    dx = -22 * tramo(t, 2.0, 2.8) + 44 * tramo(t, 2.8, 4.2) - 22 * tramo(t, 4.2, 4.9)
    camina = 2.0 < t < 4.9
    # salto con aplastado al despegar y caer
    salto = 16 * math.sin(math.pi * (t - 5.3) / 0.7) if 5.3 < t < 6.0 else 0.0
    aplasta = 0.0
    for momento in (5.2, 6.1):
        aplasta += 0.16 * max(0.0, 1 - abs(t - momento) / 0.14)
    respira = 0.025 * math.sin(2 * math.pi * t / 1.6)
    sy = 1 - aplasta + respira + (0.06 if salto > 6 else 0)
    sx = 1 + aplasta * 0.7 - respira * 0.5
    cx = ANCHO / 2 + dx
    rebote = abs(math.sin(math.pi * t * 4)) * 3 if camina else 0.0
    suelo = PISO - salto - rebote

    def caja(x0, y0, x1, y1, color):
        """Coordenadas relativas al centro y a los pies."""
        d.rectangle(((cx + x0 * sx) * S, (suelo + y0 * sy) * S, (cx + x1 * sx) * S, (suelo + y1 * sy) * S), fill=color)

    sombra = max(0.35, 1 - salto / 28)
    d.ellipse(((cx - 42 * sombra) * S, (PISO - 2) * S, (cx + 42 * sombra) * S, (PISO + 6) * S),
              fill=(0, 0, 0, int(170 * sombra)))

    for i, x in enumerate((-34, -18, 10, 26)):  # patas
        sube = max(0.0, math.sin(2 * math.pi * t * 2 + (i % 2) * math.pi)) * 7 if camina else (6 if salto > 4 else 0)
        caja(x, -20, x + 8, -sube, CORAL)
    caja(-40, -72, 40, -18, CORAL)  # cuerpo

    saluda = tramo(t, 6.2, 6.5) * (1 - tramo(t, 7.5, 7.8))
    izq = 18 * (salto / 20) + (4 * math.sin(2 * math.pi * t * 2) if camina else 0)
    der = 18 * (salto / 20) - (4 * math.sin(2 * math.pi * t * 2) if camina else 0)
    der += saluda * (22 + 9 * math.sin(2 * math.pi * (t - 6.2) * 3))
    caja(-56, -50 - izq, -40, -34 - izq, CORAL)
    caja(40, -50 - der, 56, -34 - der, CORAL)

    # ojos: miran a los lados, parpadean y se ponen contentos al saludar
    mira = -7 * tramo(t, 0.4, 0.55) + 14 * tramo(t, 1.1, 1.25) - 7 * tramo(t, 1.8, 1.95)
    if camina:
        mira = -6 if t < 2.8 or t > 4.2 else 6
    parpadea = any(abs(t - m) < 0.09 for m in (0.15, 1.55, 4.55, 7.9))
    for x in (-24, 16):
        x += mira
        if saluda > 0.5:  # ^ ^
            for lado in (-1, 1):
                d.line(((cx + (x + 4) * sx) * S, (suelo - 60 * sy) * S,
                        (cx + (x + 4 + lado * 7) * sx) * S, (suelo - 49 * sy) * S), fill=NEGRO, width=5 * S)
        elif parpadea:
            caja(x, -53, x + 8, -50, NEGRO)
        else:
            caja(x, -62, x + 8, -45, NEGRO)

    # el asterisco de Claude gira arriba, y chispas al saltar
    pulso = 1 + 0.18 * math.sin(2 * math.pi * t / 2)
    asterisco(d, 220, 24, 11 * pulso, 2 * math.pi * t / 8, (240, 170, 130, 255), 3.2)
    if 5.5 < t < 6.4:
        avance = (t - 5.5) / 0.9
        for k in range(6):
            a = k * math.pi / 3 + 0.5
            asterisco(d, cx + math.cos(a) * (48 + 26 * avance), 50 + math.sin(a) * (28 + 16 * avance),
                      4 * (1 - avance) + 1, a, (255, 200, 160, int(255 * (1 - avance))), 1.6)
    return img.resize((ANCHO, ALTO), Image.LANCZOS)


def escena_claude(res, fuente):
    letra = ImageFont.truetype(str(fuente), 15 * S)
    simbolos = []
    for i, ch in enumerate(("{ }", ";", "</>", "()", "=>", "#", "[ ]", "&&")):
        lado = -1 if i % 2 == 0 else 1
        orden = i // 2  # cuatro por lado, en dos columnas y a destiempo para que no se encimen
        x = ANCHO / 2 + lado * (86 if orden % 2 == 0 else 116)
        tono = CORAL if i % 3 == 0 else (140, 135, 125)
        simbolos.append((x, 100, orden / 4 + (0.12 if lado > 0 else 0), ch, tono))
    guardar([mascota(n / 15, simbolos, letra) for n in range(120)], res / "mascota.webp", 67)


def estados_claude(res, fuente):
    """'Pensando…' como en la terminal: asterisco girando y un brillo que recorre las letras."""
    letra = ImageFont.truetype(str(fuente), 28 * S)
    for i, palabra in enumerate(PALABRAS):
        ancho = letra.getlength(palabra) / S
        x0 = (300 - ancho - 30) / 2
        mascara = Image.new("L", (300 * S, 38 * S), 0)
        ImageDraw.Draw(mascara).text(((x0 + 30) * S, 19 * S), palabra, font=letra, fill=255, anchor="lm")
        cuadros = []
        for n in range(24):
            t = n / 24
            img = Image.new("RGBA", mascara.size, CORAL + (0,))
            brillo = Image.new("L", mascara.size, 0)
            centro = (x0 + 10 + (ancho + 60) * t) * S
            ImageDraw.Draw(brillo).rectangle((centro - 16 * S, 0, centro + 16 * S, 38 * S), fill=255)
            brillo = brillo.filter(ImageFilter.GaussianBlur(10 * S))
            color = Image.composite(Image.new("RGB", mascara.size, (255, 232, 214)),
                                    Image.new("RGB", mascara.size, CORAL), brillo).convert("RGBA")
            color.putalpha(mascara)
            img.alpha_composite(color)
            radio = 6 + 3.5 * abs(math.sin(math.pi * t * 2))
            asterisco(ImageDraw.Draw(img), x0 + 12, 19, radio, math.pi * t, CORAL + (255,), 2.6)
            cuadros.append(img.resize((300, 38), Image.LANCZOS))
        guardar(cuadros, res / f"estado{i}.webp", 75)


PALABRAS = ("Pensando…", "Compilando…", "Creando…", "Depurando…", "Cavilando…", "Cafeinando…")


def bicho(d, cx=150, suelo=PISO, sy=1.0, izq=0.0, der=0.0, ojos="normal", mira=0, color=CORAL, patas=(0, 0, 0, 0)):
    """La mascota en cualquier pose; izq/der es cuanto sube cada brazo (negativo: caido)."""
    def caja(x0, y0, x1, y1, tono):
        d.rectangle(((cx + x0) * S, (suelo + y0 * sy) * S, (cx + x1) * S, (suelo + y1 * sy) * S), fill=tono)

    def linea(x0, y0, x1, y1, tono, grosor=5):
        d.line(((cx + x0) * S, (suelo + y0 * sy) * S, (cx + x1) * S, (suelo + y1 * sy) * S), fill=tono,
               width=int(grosor * S))

    for i, x in enumerate((-34, -18, 10, 26)):
        caja(x, -20, x + 8, -patas[i], color)
    caja(-40, -72, 40, -18, color)
    caja(-56, -50 - izq, -40, -34 - izq, color)
    caja(40, -50 - der, 56, -34 - der, color)
    for i, x in enumerate((-24, 16)):
        x += mira
        if ojos == "feliz":
            linea(x + 4, -60, x - 3, -49, NEGRO)
            linea(x + 4, -60, x + 11, -49, NEGRO)
        elif ojos == "triste":
            lado = -1 if i == 0 else 1
            linea(x - 2, -56 + lado * 4, x + 10, -56 - lado * 4, NEGRO)
            caja(x + 1, -50, x + 7, -45, NEGRO)
        elif ojos == "cerrado":
            caja(x, -53, x + 8, -50, NEGRO)
        else:
            caja(x, -62, x + 8, -45, NEGRO)


def lienzo():
    img = Image.new("RGBA", (ANCHO * S, ALTO * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((108 * S, (PISO - 2) * S, 192 * S, (PISO + 6) * S), fill=(0, 0, 0, 160))
    return img, d


def listo(img):
    return img.resize((ANCHO, ALTO), Image.LANCZOS)


def caja_(d, x0, y0, x1, y1, color, radio=0):
    d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), radius=radio * S, fill=color)


def teclea(t, letra):
    """Programando: la laptop enfrente, las manos teclean y brota codigo."""
    img, d = lienzo()
    golpe = int(t * 12) % 2
    rebote = 1.5 * math.sin(2 * math.pi * t * 2)
    bicho(d, suelo=PISO - rebote, izq=-8 + golpe * 7, der=-1 - golpe * 7, ojos="cerrado" if 2.0 < t < 2.15 else "normal",
          mira=int(4 * math.sin(2 * math.pi * t / 2)))
    caja_(d, 112, 66, 188, 96, (70, 74, 84, 255), 4)
    caja_(d, 102, 92, 198, 98, (120, 126, 138, 255), 3)
    asterisco(d, 150, 80, 6 + math.sin(2 * math.pi * t), t, (240, 170, 130, 255), 2)
    for i, (x, texto_) in enumerate(((62, "def x:"), (238, "ok ✓"), (52, "return"), (248, "+42"))):
        edad = (t / 2 + i / 4) % 1.0
        d.text((x * S, (92 - 66 * edad) * S), texto_, font=letra, anchor="mm",
               fill=((155, 196, 138) if i % 2 else (217, 119, 87)) + (int(255 * math.sin(math.pi * edad)),))
    return listo(img)


def baila(t, letra):
    """Con musica: se mece, alterna los brazos y suben notas."""
    img, d = lienzo()
    paso = math.sin(2 * math.pi * t)
    salto = 7 * abs(math.sin(2 * math.pi * t))
    bicho(d, cx=150 + 18 * paso, suelo=PISO - salto, sy=1 - 0.07 * (1 - abs(paso)), izq=20 * max(0, paso),
          der=20 * max(0, -paso), ojos="feliz", patas=(6 * max(0, paso), 0, 0, 6 * max(0, -paso)))
    for i, x in enumerate((72, 228, 56, 246, 90, 212)):
        edad = (t / 2 + i / 6) % 1.0
        nx, ny = x + 6 * math.sin(edad * 8 + i), 90 - 70 * edad
        color = ((240, 170, 130), (143, 182, 229), (155, 196, 138))[i % 3] + (int(255 * math.sin(math.pi * edad)),)
        d.ellipse(((nx - 5) * S, (ny - 3) * S, (nx + 3) * S, (ny + 4) * S), fill=color)
        d.line(((nx + 2) * S, ny * S, (nx + 2) * S, (ny - 15) * S), fill=color, width=2 * S)
        d.line(((nx + 2) * S, (ny - 15) * S, (nx + 9) * S, (ny - 11) * S), fill=color, width=3 * S)
    return listo(img)


def cafe(t, letra):
    """Pausa del cafe: levanta la taza, sorbe y suspira contento."""
    img, d = lienzo()
    sube = 20 * (tramo(t, 0.7, 1.2) - tramo(t, 2.4, 2.9))
    sorbo = 1.3 < t < 2.3
    bicho(d, suelo=PISO + (1 if sorbo else 0), der=sube - 4, izq=-4, ojos="feliz" if sorbo or t > 3.2 else "normal",
          mira=4 if t < 0.7 or 2.4 < t < 3.0 else 0)
    tx, ty = 206 - sube * 1.5, 62 - sube * 0.7
    caja_(d, tx - 11, ty - 8, tx + 11, ty + 14, (240, 238, 230, 255), 4)
    d.arc(((tx + 7) * S, (ty - 4) * S, (tx + 19) * S, (ty + 8) * S), -100, 100, fill=(240, 238, 230, 255), width=3 * S)
    caja_(d, tx - 8, ty - 7, tx + 8, ty - 3, (122, 74, 44, 255), 2)
    for k in range(3):
        edad = (t / 1.5 + k / 3) % 1.0
        px = tx - 5 + 5 * k + 4 * math.sin(edad * 7 + k)
        py = ty - 12 - 26 * edad
        r = 2 + 3 * edad
        d.ellipse(((px - r) * S, (py - r) * S, (px + r) * S, (py + r) * S),
                  fill=(200, 196, 190, int(150 * (1 - edad))))
    return listo(img)


def sobre(d, x, y, w, color=(240, 238, 230, 255)):
    h = w * 0.66
    caja_(d, x - w / 2, y - h / 2, x + w / 2, y + h / 2, color, 3)
    d.line(((x - w / 2 + 2) * S, (y - h / 2 + 2) * S, x * S, (y + 2) * S, (x + w / 2 - 2) * S, (y - h / 2 + 2) * S),
           fill=(217, 119, 87, 255), width=int(2.5 * S))


def mensaje(t, letra):
    """Tienes avisos: brinca con el sobre en la mano."""
    img, d = lienzo()
    salto = 11 * abs(math.sin(2 * math.pi * t))
    bicho(d, suelo=PISO - salto, der=24 + 3 * math.sin(4 * math.pi * t), izq=salto, ojos="normal", mira=5)
    sobre(d, 216, 34 - salto, 38)
    pulso = 1 + 0.2 * math.sin(4 * math.pi * t)
    bx, by, r = 235, 22 - salto, 9 * pulso
    d.ellipse(((bx - r) * S, (by - r) * S, (bx + r) * S, (by + r) * S), fill=(255, 82, 82, 255))
    caja_(d, bx - 1.5, by - 6, bx + 1.5, by + 1, (255, 255, 255, 255))
    caja_(d, bx - 1.5, by + 3, bx + 1.5, by + 6, (255, 255, 255, 255))
    for k in range(3):
        edad = (t + k / 3) % 1.0
        sobre(d, 90 - 36 * edad, 74 - 40 * edad, 14 + 6 * edad, (240, 238, 230, int(220 * (1 - edad))))
    return listo(img)


def rayo_(d, x, y, e, color):
    d.polygon([((x + a * e) * S, (y + b * e) * S) for a, b in
               ((3, -12), (-7, 3), (-1, 3), (-4, 13), (8, -3), (1, -3))], fill=color)


def carga(t, letra):
    """Comiendo energia: le llueven rayos y se pone feliz."""
    img, d = lienzo()
    traga = abs(math.sin(2 * math.pi * t))
    bicho(d, sy=1 + 0.06 * traga, izq=10 * traga, der=10 * traga, ojos="feliz")
    for k in range(5):
        edad = (t / 1.5 + k / 5) % 1.0
        x0 = (60, 240, 90, 214, 150)[k]
        x, y = x0 + (150 - x0) * edad, 12 + 40 * edad
        rayo_(d, x, y, 1.1 - 0.5 * edad, (255, 214, 70, int(255 * math.sin(math.pi * edad))))
    return listo(img)


def triste(letra):
    """Sin pila: quieto, encorvado, con los brazos caidos y una lagrima."""
    img, d = lienzo()
    bicho(d, sy=0.86, izq=-14, der=-14, ojos="triste", color=(146, 92, 74))
    d.polygon([(126 * S, 54 * S), (122 * S, 62 * S), (130 * S, 62 * S)], fill=(143, 182, 229, 255))
    d.ellipse((122 * S, 59 * S, 130 * S, 67 * S), fill=(143, 182, 229, 255))
    caja_(d, 208, 26, 244, 44, (255, 82, 82, 255), 3)
    caja_(d, 211, 29, 241, 41, (20, 20, 19, 255), 2)
    caja_(d, 244, 31, 248, 39, (255, 82, 82, 255), 1)
    caja_(d, 213, 31, 219, 39, (255, 82, 82, 255))
    return listo(img)


def rutinas_claude(res, fuente):
    letra = ImageFont.truetype(str(fuente), 13 * S)
    for nombre, hacer, segundos in (("teclea", teclea, 4), ("baila", baila, 2), ("cafe", cafe, 4),
                                    ("mensaje", mensaje, 2), ("carga", carga, 3)):
        guardar([hacer(n / 15, letra) for n in range(segundos * 15)], res / f"{nombre}.webp", 67)
    triste(letra).save(res / "triste.png")


def mascota_xml():
    return ('<Group x="75" y="24" width="300" height="106" name="mascota">\n'
            '            <Variant mode="AMBIENT" target="alpha" value="0" />\n            '
            + escenas_xml(300, 106, ["mascota", "teclea", "baila", "cafe"], "mensaje", "triste", "carga")
            + '\n        </Group>')


def texto_xml(w, h, contenido, color, tam, fuente="jbmono", extra=""):
    return (f'<PartText x="0" y="0" width="{w}" height="{h}">{extra}<Text align="CENTER">'
            f'<Font family="{fuente}" size="{tam}" color="{color}">{contenido}</Font></Text></PartText>')


def alfa(valor):
    return f'<Transform target="alpha" value="{valor.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")}" />'


def linea_xml(x, y, w, h, normal, tam, fuente):
    """El renglon de la fecha: avisa poca pila o cuantos avisos tienes."""
    cuantos = '<Template>%d avisos nuevos<Parameter expression="[UNREAD_NOTIFICATION_COUNT]" /></Template>'
    avisos = (f'<Group x="0" y="0" width="{w}" height="{h}" name="conAvisos">'
              + texto_xml(w, h, cuantos, "#FFC857", tam, fuente, alfa("([SECOND] % 6) < 3 ? 255 : 0"))
              + f'<Group x="0" y="0" width="{w}" height="{h}" name="sinTurno">'
              + alfa("([SECOND] % 6) < 3 ? 0 : 255") + normal + "</Group></Group>")
    contenido = segun([(POCA, texto_xml(w, h, "poca pila… cárgame", "#FF5252", tam, fuente)), (AVISOS, avisos)], normal)
    return f'<Group x="{x}" y="{y}" width="{w}" height="{h}" name="linea">{contenido}</Group>'


def linea_claude():
    fecha = ('<Template>// %s %s %s<Parameter expression="[DAY_OF_WEEK_S]" />'
             '<Parameter expression="[DAY]" /><Parameter expression="[MONTH_S]" /></Template>')
    normal = texto_xml(360, 38, fecha, "#8C877D", 28, "jbmono", alfa("([SECOND] % 10) < 7 ? 255 : 0"))
    for i in range(len(PALABRAS)):
        turno = f"(([SECOND] % 10) >= 7 && ((floor([SECOND] / 10) + [MINUTE]) % {len(PALABRAS)}) == {i}) ? 255 : 0"
        normal += (f'<Group x="30" y="0" width="300" height="38" name="estado{i}">{alfa(turno)}'
                   f'{animado(0, 0, 300, 38, f"estado{i}")}</Group>')
    normal = f'<Group x="0" y="0" width="360" height="38" name="normal">{normal}</Group>'
    return linea_xml(45, 248, 360, 38, normal, 27, "jbmono")


def claude():
    res = RAIZ / "caratula-claude/res/drawable-nodpi"
    fuentes = RAIZ / "caratula-claude/res/font"
    escena_claude(res, fuentes / "jbmono_bold.ttf")
    rutinas_claude(res, fuentes / "jbmono_bold.ttf")
    estados_claude(res, fuentes / "jbmono.ttf")
    ruta = RAIZ / "caratula-claude/res/raw/watchface.xml"
    texto = ruta.read_text(encoding="utf-8")
    for desde, hasta, nuevo in (("<!-- Mascota en pixeles -->", "<!-- Prompt,", mascota_xml()),
                                ("<!-- Fecha como comentario de codigo -->", "<!-- Datos -->", linea_claude())):
        i, j = texto.index(desde), texto.index(hasta)
        texto = texto[:i] + desde + "\n        " + nuevo + "\n\n        " + texto[j:]
    minidom.parseString(texto.encode("utf-8"))
    ruta.write_text(texto, encoding="utf-8")


# ------------------------------------------------------------------ ChatGPT
def voz(n, total, logo):
    """Un cuadro: logo girando, resplandor que respira, ondas que salen y barras de voz."""
    t = n / total
    img = Image.new("RGBA", (300 * S, 108 * S), (0, 0, 0, 0))
    cx, cy = 150, 54

    def disco(capa, r, color):
        ImageDraw.Draw(capa).ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), fill=color)

    respira = (1 - math.cos(2 * math.pi * t * 2)) / 2
    halo = Image.new("RGBA", img.size, (16, 163, 127, 0))
    disco(halo, 40 + 7 * respira, (16, 163, 127, 150))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(7 * S)))
    d = ImageDraw.Draw(img)
    for k in range(3):  # ondas que se expanden
        edad = (t * 2 + k / 3) % 1.0
        r = 36 + 22 * edad
        d.ellipse(((cx - r) * S, (cy - r * 0.94) * S, (cx + r) * S, (cy + r * 0.94) * S),
                  outline=(25, 201, 156, int(150 * (1 - edad))), width=int(2 * S))
    centro = Image.new("RGBA", img.size, (0, 0, 0, 0))
    disco(centro, 38 + 2 * respira, (16, 163, 127, 255))
    img.alpha_composite(centro)

    for lado, inicio in ((-1, 85), (1, 205)):
        for i in range(5):
            x = inicio + lado * i * 14 - (4 if lado < 0 else 0)
            fase = i * 0.9 + (0.7 if lado > 0 else 0)
            mezcla = abs(math.sin(2 * math.pi * t * 3 - fase)) * 0.65 + abs(math.sin(2 * math.pi * t * 5 - fase * 2)) * 0.35
            alto = 7 + 44 * mezcla * (1 - i * 0.15)
            ImageDraw.Draw(img).rounded_rectangle((x * S, (cy - alto / 2) * S, (x + 8) * S, (cy + alto / 2) * S),
                                                  radius=4 * S, fill=(25, 201, 156, 255 - i * 42))

    lado_logo = int((60 + 5 * respira) * S)
    # el nudo es igual cada 60 grados: girar 120 por ciclo no deja salto
    giro = logo.resize((lado_logo, lado_logo), Image.LANCZOS).rotate(-120 * t, resample=Image.BICUBIC)
    img.alpha_composite(giro, (cx * S - lado_logo // 2, cy * S - lado_logo // 2))
    return img.resize((300, 108), Image.LANCZOS)


def escena_chatgpt(res):
    logo = Image.open(RAIZ / "logo_chatgpt.png").convert("RGBA")
    guardar([voz(n, 60, logo) for n in range(60)], res / "voz.webp", 67)


def orbita(n, total, logo, estado):
    """Variantes de ChatGPT: orbitas, ondas, con avisos o triste."""
    t = n / total
    img = Image.new("RGBA", (300 * S, 108 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, cy = 150, 54
    triste_ = estado == "triste"
    salto = 6 * abs(math.sin(2 * math.pi * t)) if estado == "avisos" else (-8 if triste_ else 0)
    cy -= salto

    def disco(x, y, r, color):
        d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=color)

    if estado == "orbitas":
        for k, (rx, ry, vueltas) in enumerate(((66, 20, 1), (98, 34, -1), (130, 14, 2))):
            d.ellipse(((cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S), outline=(25, 201, 156, 60), width=S)
            for j in range(3):
                for cola in range(6):
                    a = 2 * math.pi * (vueltas * (t - cola * 0.012) + j / 3 + k * 0.13)
                    disco(cx + rx * math.cos(a), cy + ry * math.sin(a), 4.5 - cola * 0.55, (140, 240, 210, 255 - cola * 40))
    if estado == "ondas":
        for k, (amp, color) in enumerate(((22, (25, 201, 156, 255)), (15, (90, 170, 255, 200)), (28, (170, 240, 218, 120)))):
            puntos = []
            for x in range(8, 293, 3):
                envolvente = math.exp(-((x - cx) / 105) ** 2)
                y = cy + amp * envolvente * math.sin(x * 0.055 * (1 + k * 0.3) - 2 * math.pi * t * (k + 1) + k)
                puntos.append((x * S, y * S))
            d.line(puntos, fill=color, width=int(3.2 * S), joint="curve")
    tono = (92, 104, 100, 255) if triste_ else (16, 163, 127, 255)
    disco(cx, cy, 38, tono)
    lado = 60 * S
    giro = 0 if triste_ else -120 * t
    marca = logo.resize((lado, lado), Image.LANCZOS).rotate(giro, resample=Image.BICUBIC)
    if triste_:
        marca.putalpha(marca.getchannel("A").point(lambda v: int(v * 0.55)))
    img.alpha_composite(marca, (cx * S - lado // 2, int(cy * S) - lado // 2))
    d = ImageDraw.Draw(img)
    if estado == "avisos":
        pulso = 1 + 0.18 * math.sin(4 * math.pi * t)
        disco(cx + 30, cy - 28, 12 * pulso, (255, 82, 82, 255))
        caja_(d, cx + 28.5, cy - 35, cx + 31.5, cy - 27, (255, 255, 255, 255))
        caja_(d, cx + 28.5, cy - 24, cx + 31.5, cy - 21, (255, 255, 255, 255))
        for lado_ in (-1, 1):
            for k in range(3):
                edad = (t * 2 + k / 3) % 1.0
                r = 44 + 26 * edad
                d.arc(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), -30 if lado_ > 0 else 150,
                      30 if lado_ > 0 else 210, fill=(25, 201, 156, int(255 * (1 - edad))), width=3 * S)
    if triste_:
        for lado_ in (-1, 1):
            for i in range(5):
                x = cx + lado_ * (54 + i * 14)
                caja_(d, x - 4, 54 - 3, x + 4, 54 + 3, (110, 120, 116, 200 - i * 30), 3)
        d.polygon([((cx - 33) * S, (cy + 14) * S), ((cx - 38) * S, (cy + 24) * S), ((cx - 28) * S, (cy + 24) * S)],
                  fill=(143, 182, 229, 255))
        disco(cx - 33, cy + 25, 5, (143, 182, 229, 255))
    return img.resize((300, 108), Image.LANCZOS)


def escena_chatgpt(res):
    logo = Image.open(RAIZ / "logo_chatgpt.png").convert("RGBA")
    guardar([voz(n, 60, logo) for n in range(60)], res / "voz.webp", 67)
    for nombre, total in (("orbitas", 60), ("ondas", 45), ("avisos", 30)):
        guardar([orbita(n, total, logo, nombre) for n in range(total)], res / f"{nombre}.webp", 67)
    orbita(0, 1, logo, "triste").save(res / "triste.png")


def logo_chatgpt():
    return ('\n        <Group x="75" y="24" width="300" height="108" name="logoVivo">\n'
            '            <Variant mode="AMBIENT" target="alpha" value="0" />\n            '
            + escenas_xml(300, 108, ["voz", "orbitas", "ondas"], "avisos", "triste") + '\n        </Group>')


def chispa(n, total, marca, estado):
    """El destello de Gemini: respira, en trio, aurora, con avisos o triste."""
    t = n / total
    img = Image.new("RGBA", (300 * S, 108 * S), (0, 0, 0, 0))
    cx, cy = 150, 54
    onda = math.sin(2 * math.pi * t)

    def poner(x, y, lado, giro=0, fuerza=1.0, gris=False):
        px = max(4, int(lado * S))
        c = marca.resize((px, px), Image.LANCZOS).rotate(giro, resample=Image.BICUBIC, expand=True)
        if gris:
            a = c.getchannel("A")
            c = c.convert("L").convert("RGBA")
            c.putalpha(a)
        if fuerza < 1:
            c.putalpha(c.getchannel("A").point(lambda v: int(v * fuerza)))
        img.alpha_composite(c, (int(x * S - c.width / 2), int(y * S - c.height / 2)))

    d = ImageDraw.Draw(img)
    if estado == "aurora":
        capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
        a = ImageDraw.Draw(capa)
        for k, color in enumerate(((66, 133, 244, 190), (155, 114, 203, 180), (217, 101, 112, 170))):
            puntos = [(x * S, (cy + 22 * math.exp(-((x - cx) / 100) ** 2) * math.sin(x * 0.045 + 2 * math.pi * t + k * 2)) * S)
                      for x in range(10, 291, 4)]
            a.line(puntos, fill=color, width=9 * S, joint="curve")
        img.alpha_composite(capa.filter(ImageFilter.GaussianBlur(4 * S)))
        poner(cx, cy, 78 + 8 * onda)
    elif estado == "trio":
        for k, lado in enumerate((46, 34, 26)):
            a = 2 * math.pi * (t + k / 3)
            poner(cx + 78 * math.cos(a), cy + 22 * math.sin(a), lado, 360 * t, 0.95)
        poner(cx, cy, 70 + 6 * onda, -90 * t)
    elif estado == "respira":
        halo = Image.new("RGBA", img.size, (120, 100, 220, 0))
        ImageDraw.Draw(halo).ellipse(((cx - 34) * S, (cy - 34) * S, (cx + 34) * S, (cy + 34) * S),
                                     fill=(120, 100, 220, int(90 + 60 * onda)))
        img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(11 * S)))
        poner(cx, cy, 82 + 12 * onda, 90 * t)
        for k, (x, y) in enumerate(((86, 30), (214, 74), (66, 72), (236, 34), (110, 86), (196, 20))):
            brillo = max(0.0, math.sin(2 * math.pi * (t * 2 + k / 6)))
            if brillo > 0.05:
                poner(x, y, 8 + 14 * brillo, 0, brillo)
    elif estado == "avisos":
        salto = 8 * abs(math.sin(2 * math.pi * t))
        poner(cx, cy - salto, 80, 12 * math.sin(4 * math.pi * t))
        d = ImageDraw.Draw(img)
        r = 12 * (1 + 0.18 * math.sin(4 * math.pi * t))
        bx, by = cx + 36, cy - 30 - salto
        d.ellipse(((bx - r) * S, (by - r) * S, (bx + r) * S, (by + r) * S), fill=(255, 82, 82, 255))
        caja_(d, bx - 1.5, by - 7, bx + 1.5, by + 1, (255, 255, 255, 255))
        caja_(d, bx - 1.5, by + 4, bx + 1.5, by + 7, (255, 255, 255, 255))
        for k in range(3):
            edad = (t + k / 3) % 1.0
            sobre(d, 96 - 50 * edad, 80 - 46 * edad, 16 + 8 * edad, (240, 238, 255, int(230 * (1 - edad))))
    else:  # triste
        poner(cx, cy + 8, 64, 14, 0.6, gris=True)
        d = ImageDraw.Draw(img)
        d.polygon([(122 * S, 66 * S), (117 * S, 76 * S), (127 * S, 76 * S)], fill=(143, 182, 229, 255))
        d.ellipse((117 * S, 72 * S, 127 * S, 82 * S), fill=(143, 182, 229, 255))
    return img.resize((300, 108), Image.LANCZOS)


def escena_gemini(res, marca):
    marca = marca.convert("RGBA")
    for nombre, total in (("respira", 60), ("trio", 60), ("aurora", 45), ("avisos", 30)):
        guardar([chispa(n, total, marca, nombre) for n in range(total)], res / f"{nombre}.webp", 67)
    chispa(0, 1, marca, "triste").save(res / "triste.png")


def logo_gemini():
    return ('\n        <Group x="75" y="24" width="300" height="108" name="logoVivo">\n'
            '            <Variant mode="AMBIENT" target="alpha" value="0" />\n            '
            + escenas_xml(300, 108, ["respira", "trio", "aurora"], "avisos", "triste") + '\n        </Group>')


if __name__ == "__main__":
    claude()
    print("listo")

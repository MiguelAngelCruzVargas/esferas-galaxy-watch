"""Animaciones propias (WEBP en bucle) de las caratulas Claude Code y ChatGPT.

Ejecutado solo, anima la caratula Claude. La de ChatGPT la llama generar_ia.py."""
import math
import re
from pathlib import Path
from xml.dom import minidom

import numpy as np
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
# de noche y quieto: pasadas las 11, o de madrugada sin haber caminado ni tener el pulso alto
NOCHE = ("(([HOUR_0_23] >= 23 || ([HOUR_0_23] < 7 && [STEP_COUNT] < 150)) && [HEART_RATE] < 130)")


def segun(casos, defecto):
    """El primer caso que se cumple; solo ese existe (los demas no gastan)."""
    expresiones = "".join(f'<Expression name="c{i}"><![CDATA[{e}]]></Expression>' for i, (e, _) in enumerate(casos))
    comparar = "".join(f'<Compare expression="c{i}">{x}</Compare>' for i, (_, x) in enumerate(casos))
    return f'<Condition><Expressions>{expresiones}</Expressions>{comparar}<Default>{defecto}</Default></Condition>'


def escenas_xml(w, h, rutinas, avisos, triste, carga=None, noche=None):
    """Triste sin pila (quieto), cargando, con avisos, o una rutina distinta cada 20 segundos."""
    turno = f"(([MINUTE] * 3 + floor([SECOND] / 20)) % {len(rutinas)})"
    casos = [(POCA, quieto(0, 0, w, h, triste))]
    if noche:
        casos.append((NOCHE, animado(0, 0, w, h, noche)))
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


def duerme(t, letra):
    """De noche y sin movimiento: duerme; a ratos entreabre un ojo, bosteza y se vuelve a dormir."""
    img, d = lienzo()
    respira = math.sin(2 * math.pi * t / 3)
    bosteza = tramo(t, 8.4, 9.0) * (1 - tramo(t, 10.0, 10.8))
    sy = 0.9 + 0.035 * respira + 0.1 * bosteza
    bicho(d, sy=sy, izq=-9 + 30 * bosteza, der=-9 + 30 * bosteza, ojos="cerrado", color=(190, 105, 77))
    if 6.8 < t < 8.2:  # asoma un ojo
        abre = tramo(t, 6.8, 7.2) * (1 - tramo(t, 7.8, 8.2))
        caja_(d, 166, PISO - (53 + 8 * abre) * sy, 174, PISO - 50 * sy + 3 * abre, NEGRO)
    if bosteza > 0.15:
        r = 7 * bosteza
        d.ellipse(((150 - r) * S, (PISO - 36 * sy - r) * S, (150 + r) * S, (PISO - 36 * sy + r * 1.3) * S), fill=NEGRO)
    # gorro de dormir
    cima = PISO - 72 * sy
    vaiven = 3 * respira
    d.polygon([(120 * S, (cima + 3) * S), (176 * S, (cima + 3) * S), (186 * S, (cima - 16) * S),
               ((202 + vaiven) * S, (cima - 4) * S), (170 * S, (cima - 22) * S), (140 * S, (cima - 14) * S)],
              fill=(92, 118, 190, 255))
    caja_(d, 116, cima - 1, 180, cima + 7, (205, 214, 240, 255), 4)
    px, py = 203 + vaiven, cima - 2
    d.ellipse(((px - 6) * S, (py - 6) * S, (px + 6) * S, (py + 6) * S), fill=(205, 214, 240, 255))
    # luna y zzz (solo mientras duerme)
    d.ellipse((60 * S, 22 * S, 84 * S, 46 * S), fill=(232, 224, 190, 210))
    d.ellipse((68 * S, 17 * S, 92 * S, 41 * S), fill=(0, 0, 0, 0))
    if t < 6.5 or t > 11:
        for k in range(3):
            edad = (t / 3 + k / 3) % 1.0
            d.text(((200 + 34 * edad + 3 * math.sin(edad * 6)) * S, (60 - 44 * edad) * S), "z", font=letra,
                   anchor="mm", fill=(175, 196, 255, int(255 * math.sin(math.pi * edad))))
    return listo(img)


def redondo(d, x, y, r, color):
    d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=color)


def forma(d, puntos, color):
    d.polygon([(x * S, y * S) for x, y in puntos], fill=color)


def gota(d, x, y, color=(143, 182, 229, 255)):
    forma(d, ((x, y - 7), (x - 4, y + 1), (x + 4, y + 1)), color)
    redondo(d, x, y + 1, 4, color)


def come(t, letra):
    """Hora de comer: le da mordidas a su taco."""
    img, d = lienzo()
    muerde = (t % 1.0) < 0.5
    bicho(d, sy=1 - (0.04 if muerde else 0), der=14 if muerde else 6, izq=-4, ojos="feliz" if muerde else "normal",
          mira=0 if muerde else 5)
    x, y = (186, 66) if muerde else (200, 72)
    for k, (dx, color) in enumerate(((-14, (90, 170, 80)), (-4, (225, 80, 60)), (6, (90, 170, 80)), (14, (225, 80, 60)))):
        redondo(d, x + dx, y - 9 - (k % 2) * 3, 7, color + (255,))
    d.pieslice(((x - 24) * S, (y - 20) * S, (x + 24) * S, (y + 20) * S), 0, 180, fill=(238, 188, 80, 255))
    d.rectangle(((x - 24) * S, (y - 8) * S, (x + 24) * S, y * S), fill=(238, 188, 80, 255))
    if int(t) % 4 >= 2:  # ya lleva una mordida
        redondo(d, x - 24, y - 4, 9, (0, 0, 0, 0))
    for k in range(4):
        edad = (t + k / 4) % 1.0
        redondo(d, 128 - 26 * edad - k * 3, 62 + 30 * edad, 1.8, (238, 188, 80, int(255 * (1 - edad))))
    return listo(img)


def juega(t, letra):
    """Rato libre: con su control, concentrado, y de pronto gana."""
    img, d = lienzo()
    gana = t > 3.0
    temblor = 0 if gana else int(t * 10) % 2
    bicho(d, cx=150 + (0 if gana else 3 * math.sin(2 * math.pi * t)), suelo=PISO - (8 * abs(math.sin(2 * math.pi * t)) if gana else 0),
          izq=14 if gana else -10 + temblor * 3, der=14 if gana else -7 - temblor * 3,
          ojos="feliz" if gana else "normal", mira=0 if gana else int(5 * math.sin(2 * math.pi * t / 1.5)))
    y = 66 if gana else 78
    caja_(d, 118, y - 10, 182, y + 12, (96, 100, 116, 255), 10)
    caja_(d, 128, y - 1, 142, y + 3, (225, 228, 236, 255))
    caja_(d, 133, y - 6, 137, y + 8, (225, 228, 236, 255))
    redondo(d, 163, y + 3, 4, (255, 90, 90, 255) if temblor else (160, 60, 60, 255))
    redondo(d, 173, y - 3, 4, (120, 220, 140, 255) if not temblor else (60, 140, 80, 255))
    if gana:
        d.text((226 * S, (30 - 8 * (t - 3)) * S), "+100", font=letra, anchor="mm", fill=(255, 214, 70, 255))
        d.text((74 * S, (40 - 8 * (t - 3)) * S), "¡gg!", font=letra, anchor="mm", fill=(155, 196, 138, 255))
    return listo(img)


def corre(t, letra):
    """Pulso alto: corriendo y sudando."""
    img, d = lienzo()
    a = math.sin(4 * math.pi * t)
    bicho(d, cx=154, suelo=PISO - 5 * abs(a), izq=14 * a, der=-14 * a, mira=7,
          patas=(10 * max(0, a), 10 * max(0, -a), 10 * max(0, a), 10 * max(0, -a)))
    d.rectangle((113 * S, (30 - 5 * abs(a)) * S, 195 * S, (37 - 5 * abs(a)) * S), fill=(240, 238, 230, 255))  # banda
    for k in range(3):
        edad = (t * 2 + k / 3) % 1.0
        d.line(((88 - 50 * edad) * S, (42 + k * 18) * S, (106 - 50 * edad) * S, (42 + k * 18) * S),
               fill=(200, 196, 190, int(220 * (1 - edad))), width=3 * S)
        gota(d, 206 + 24 * edad, 30 + 14 * edad + k * 6, (143, 182, 229, int(255 * (1 - edad))))
    return listo(img)


def paraguas(t, letra):
    """Llueve: se tapa con su paraguas."""
    img, d = lienzo()
    for k in range(14):
        edad = (t * 1.5 + k * 0.137) % 1.0
        x = 62 + (k * 53) % 178
        if 108 < x < 212 and edad > 0.1:
            continue  # bajo el paraguas no llueve
        d.line((x * S, (104 * edad - 8) * S, (x - 3) * S, (104 * edad) * S), fill=(143, 182, 229, 230), width=2 * S)
    vaiven = 2 * math.sin(2 * math.pi * t)
    bicho(d, cx=150 + vaiven, sy=0.84, der=14, izq=-8, mira=int(3 * math.sin(math.pi * t)))
    d.line(((198 + vaiven) * S, 20 * S, (198 + vaiven) * S, 58 * S), fill=(200, 196, 190, 255), width=3 * S)
    techo = Image.new("RGBA", img.size, (0, 0, 0, 0))  # aparte: los huecos no deben borrar la cabeza
    t_ = ImageDraw.Draw(techo)
    t_.pieslice(((104 + vaiven) * S, 3 * S, (220 + vaiven) * S, 49 * S), 180, 360, fill=(92, 118, 190, 255))
    for k in range(4):
        redondo(t_, 118.5 + 29 * k + vaiven, 30, 11, (0, 0, 0, 0))
    img.alpha_composite(techo)
    return listo(img)


def calor(t, letra):
    """Mucho calor: lentes oscuros y sudando bajo el sol."""
    img, d = lienzo()
    respira = math.sin(2 * math.pi * t / 2)
    bicho(d, sy=0.92 + 0.03 * respira, der=-10 + 16 * max(0, math.sin(4 * math.pi * t)), izq=-12)
    y = PISO - 54 * (0.92 + 0.03 * respira)
    for x in (115, 155):
        caja_(d, x, y - 9, x + 24, y + 9, (30, 32, 40, 255), 5)
        d.line(((x + 5) * S, (y + 4) * S, (x + 12) * S, (y - 4) * S), fill=(140, 200, 255, 255), width=3 * S)
    d.line((139 * S, (y - 5) * S, 155 * S, (y - 5) * S), fill=(30, 32, 40, 255), width=3 * S)
    for k in range(8):
        a = k * math.pi / 4 + t / 2
        d.line(((240 + 16 * math.cos(a)) * S, (28 + 16 * math.sin(a)) * S, (240 + 23 * math.cos(a)) * S,
                (28 + 23 * math.sin(a)) * S), fill=(255, 196, 60, 255), width=3 * S)
    redondo(d, 240, 28, 12, (255, 214, 70, 255))
    edad = (t / 1.5) % 1.0
    gota(d, 104, 38 + 36 * edad, (143, 182, 229, int(255 * (1 - edad))))
    return listo(img)


def frio(t, letra):
    """Hace frio: bufanda, tiritando y cae nieve."""
    img, d = lienzo()
    tirita = 2 * math.sin(2 * math.pi * t * 7) if (t % 2) < 1.2 else 0
    bicho(d, cx=150 + tirita, sy=0.93, izq=-12, der=-12, mira=0)
    caja_(d, 108 + tirita, 58, 192 + tirita, 70, (200, 60, 70, 255), 4)
    caja_(d, 168 + tirita, 66, 182 + tirita, 90, (200, 60, 70, 255), 3)
    caja_(d, 168 + tirita, 76, 182 + tirita, 80, (240, 238, 230, 255))
    for k in range(9):
        edad = (t / 4 + k / 9) % 1.0
        redondo(d, 58 + (k * 47) % 186 + 5 * math.sin(edad * 9 + k), 100 * edad, 2.5, (230, 240, 255, 220))
    return listo(img)


def meta(t, letra):
    """Cumplio los pasos: levanta el trofeo entre confeti."""
    img, d = lienzo()
    salto = 8 * abs(math.sin(2 * math.pi * t))
    bicho(d, cx=140, suelo=PISO - salto, der=24, izq=salto * 2, ojos="feliz")
    x, y = 212, 34 - salto
    oro = (255, 205, 60, 255)
    d.pieslice(((x - 17) * S, (y - 30) * S, (x + 17) * S, (y + 8) * S), 0, 180, fill=oro)
    for lado in (-1, 1):
        d.arc(((x + lado * 17 - 8) * S, (y - 11) * S, (x + lado * 17 + 8) * S, (y + 1) * S), 0, 360, fill=oro, width=3 * S)
    caja_(d, x - 3, y + 6, x + 3, y + 15, oro)
    caja_(d, x - 11, y + 13, x + 11, y + 19, oro, 2)
    for k in range(16):
        edad = (t / 2 + k * 0.0625) % 1.0
        px = 58 + (k * 67) % 190
        color = ((255, 120, 100), (143, 182, 229), (155, 196, 138), (255, 214, 70))[k % 4]
        caja_(d, px + 4 * math.sin(edad * 9 + k), 100 * edad, px + 5 + 4 * math.sin(edad * 9 + k), 100 * edad + 5,
              color + (255,))
    return listo(img)


def hambre(t, letra):
    """Falta poco para comer: se agarra la panza y piensa en su taco."""
    img, d = lienzo()
    gruñe = 2 * math.sin(2 * math.pi * t * 9) if (t % 2) < 0.6 else 0
    bicho(d, cx=132 + gruñe, sy=0.94, izq=-12, der=-12, mira=7 if (t % 4) > 1.2 else 0)
    for x, y, r in ((190, 52, 4), (200, 40, 6)):
        redondo(d, x, y, r, (240, 238, 230, 255))
    caja_(d, 208, 6, 266, 46, (240, 238, 230, 255), 18)
    for dx, color in ((-10, (90, 170, 80)), (0, (225, 80, 60)), (10, (90, 170, 80))):
        redondo(d, 237 + dx, 24, 6, color + (255,))
    d.pieslice((219 * S, 10 * S, 255 * S, 40 * S), 0, 180, fill=(238, 188, 80, 255))
    for k in range(3):
        if gruñe:
            d.arc(((88 - 8 * k) * S, 56 * S, (100 - 8 * k) * S, 80 * S), 90, 270, fill=(200, 196, 190, 200), width=2 * S)
    return listo(img)


def reloj(t, letra):
    """Ya casi sale: no deja de ver el reloj y golpea el piso con la pata."""
    img, d = lienzo()
    pata = 7 * max(0.0, math.sin(2 * math.pi * t * 3))
    bicho(d, cx=134, izq=-4, der=-4, mira=8 if (t % 3) < 2.2 else 0, patas=(0, 0, 0, pata))
    redondo(d, 230, 40, 30, (240, 238, 230, 255))
    redondo(d, 230, 40, 25, (40, 42, 50, 255))
    for k in range(12):
        a = k * math.pi / 6
        redondo(d, 230 + 20 * math.cos(a), 40 + 20 * math.sin(a), 1.4, (200, 196, 190, 255))
    for largo, vuelta, grosor, color in ((13, t / 3, 4, (240, 238, 230, 255)), (20, t, 2.5, (217, 119, 87, 255))):
        a = 2 * math.pi * vuelta - math.pi / 2
        d.line((230 * S, 40 * S, (230 + largo * math.cos(a)) * S, (40 + largo * math.sin(a)) * S), fill=color,
               width=int(grosor * S))
    return listo(img)


def bosteza(t, letra):
    """Ya le dio sueno: cabecea, bosteza y se talla un ojo."""
    img, d = lienzo()
    boca = tramo(t, 0.6, 1.2) * (1 - tramo(t, 2.2, 2.8))
    cabeceo = tramo(t, 3.6, 4.8) * (1 - tramo(t, 4.8, 5.0))
    talla = 1 if 2.8 < t < 3.8 else 0
    sy = 0.92 + 0.12 * boca - 0.1 * cabeceo
    bicho(d, sy=sy, izq=-10 + 28 * boca, der=-10 + 28 * boca + talla * (22 + 4 * math.sin(2 * math.pi * t * 5)),
          ojos="cerrado" if boca > 0.3 or cabeceo > 0.4 or talla else "normal")
    if boca > 0.15:
        r = 8 * boca
        d.ellipse(((150 - r) * S, (PISO - 36 * sy - r) * S, (150 + r) * S, (PISO - 36 * sy + r * 1.3) * S), fill=NEGRO)
    d.ellipse((60 * S, 18 * S, 82 * S, 40 * S), fill=(232, 224, 190, 220))
    d.ellipse((67 * S, 13 * S, 89 * S, 35 * S), fill=(0, 0, 0, 0))
    return listo(img)


def al_tocar(img_):
    """Las reacciones llevan el fondo de la caratula para tapar la accion de abajo."""
    fondo = Image.new("RGBA", img_.size, NEGRO_FONDO + (255,))
    fondo.alpha_composite(img_)
    return fondo.convert("RGB")


NEGRO_FONDO = (20, 20, 19)


def corazon(d, x, y, r, color):
    redondo(d, x - r * 0.5, y, r * 0.62, color)
    redondo(d, x + r * 0.5, y, r * 0.62, color)
    forma(d, ((x - r * 1.07, y + r * 0.22), (x + r * 1.07, y + r * 0.22), (x, y + r * 1.4)), color)


def hola(t, letra):
    """Lo tocaste despierto: brinca, saluda y suelta corazones."""
    img, d = lienzo()
    salto = 14 * abs(math.sin(math.pi * t * 1.6)) if t < 1.25 else 0
    bicho(d, suelo=PISO - salto, der=24 + 8 * math.sin(2 * math.pi * t * 4), izq=salto, ojos="feliz")
    for k in range(5):
        edad = t / 2.2 - k * 0.1
        if 0 < edad < 1:
            corazon(d, (86, 214, 70, 232, 100)[k], 80 - 66 * edad, 5 + 3 * edad,
                    (255, 107, 129, int(255 * math.sin(math.pi * edad))))
    if t > 0.5:
        d.text((228 * S, 26 * S), "¡hola!", font=letra, anchor="mm", fill=(240, 238, 230, 255))
    return al_tocar(listo(img))


def despierta(t, letra):
    """Lo tocaste dormido: abre los ojos de golpe, mira a los lados y se vuelve a dormir."""
    img, d = lienzo()
    dormido = t > 2.2
    brinco = 12 * math.sin(math.pi * t / 0.35) if t < 0.35 else 0
    bicho(d, suelo=PISO - brinco, sy=0.9 if dormido else 1.02, izq=-9 if dormido else 8 * (t < 0.6),
          der=-9 if dormido else 8 * (t < 0.6), ojos="cerrado" if dormido else "normal",
          mira=-8 if 0.7 < t < 1.3 else (8 if 1.3 < t < 1.9 else 0), color=(190, 105, 77) if dormido else CORAL)
    if t < 0.7:
        d.text((214 * S, 24 * S), "!", font=letra, anchor="mm", fill=(255, 214, 70, 255))
    elif not dormido:
        d.text((222 * S, 24 * S), "¿eh?", font=letra, anchor="mm", fill=(240, 238, 230, 255))
    else:
        d.text((214 * S, (34 - 20 * (t - 2.2)) * S), "z", font=letra, anchor="mm", fill=(175, 196, 255, 255))
    return al_tocar(listo(img))


def rutinas_claude(res, fuente):
    # pocos cuadros por segundo: dormido gasta menos
    chica = ImageFont.truetype(str(fuente), 17 * S)
    guardar([duerme(n / 8, chica) for n in range(96)], res / "duerme.webp", 125)
    letra = ImageFont.truetype(str(fuente), 13 * S)
    for nombre, hacer, segundos in (("teclea", teclea, 4), ("baila", baila, 2), ("cafe", cafe, 4),
                                    ("mensaje", mensaje, 2), ("carga", carga, 3),
                                    ("come", come, 4), ("juega", juega, 4), ("corre", corre, 2),
                                    ("paraguas", paraguas, 2), ("calor", calor, 3), ("frio", frio, 4), ("meta", meta, 2),
                                    ("hambre", hambre, 4), ("reloj", reloj, 3), ("bosteza", bosteza, 5)):
        guardar([hacer(n / 15, letra) for n in range(segundos * 15)], res / f"{nombre}.webp", 67)
    triste(letra).save(res / "triste.png")
    grande = ImageFont.truetype(str(fuente), 19 * S)
    for nombre, hacer, segundos in (("hola", hola, 2.4), ("despierta", despierta, 3.2)):
        cuadros = [hacer(n / 15, grande) for n in range(int(segundos * 15))]
        cuadros[0].save(res / f"{nombre}.webp", save_all=True, append_images=cuadros[1:], duration=67, loop=1,
                        quality=90, method=4)


# ---- Que hace la mascota y por que: manda la primera condicion que se cumpla
_H, _S, _DIA = "[HOUR_0_23]", "[SECOND]", "[DAY_OF_WEEK]"  # DIA: 1 domingo ... 7 sabado
LLUEVE = ("([WEATHER.IS_AVAILABLE] && ([WEATHER.CONDITION] == 4 || [WEATHER.CONDITION] == 6 || "
          "[WEATHER.CONDITION] == 9 || [WEATHER.CONDITION] == 12))")
HABIL = f"({_DIA} >= 2 && {_DIA} <= 6)"

_PASOS, _MIN, _TEMP = "[STEP_COUNT]", "[MINUTE]", "[WEATHER.TEMPERATURE]"

CEREBRO = (
    # (condicion, animacion, frases): una frase es texto, o (texto con %d, dato)
    (NOCHE, "duerme", ["// zzz… shhh", "// soñando código"]),
    (CARGANDO, "carga", ["// llenando pila", ("// voy en %d de 100", "[BATTERY_PERCENT]")]),
    ("[HEART_RATE] >= 135", "corre", ["// ¡dale, dale!", ("// %d latidos", "[HEART_RATE]")]),
    (f"([STEP_COUNT] >= 8000 && {_S} < 20)", "meta", ["// ¡meta cumplida!", ("// ¡%d pasos!", _PASOS)]),
    (LLUEVE, "paraguas", ["// está lloviendo", "// no te mojes"]),
    (f"([WEATHER.IS_AVAILABLE] && {_TEMP} >= 30 && {_S} >= 20 && {_S} < 40)", "calor",
     [("// %d° ¡qué calor!", _TEMP)]),
    (f"([WEATHER.IS_AVAILABLE] && {_TEMP} <= 10 && {_S} >= 20 && {_S} < 40)", "frio",
     [("// %d°, abrígate", _TEMP)]),
    (f"({_H} >= 12 && {_H} < 21 && [STEP_COUNT] < 1500 && {_S} >= 45)", "mascota",
     ["// ¿caminamos?", ("// solo %d pasos", _PASOS)]),
    (f"{_H} < 5", "teclea", ["// ¿desvelado?", "// ya duérmete"]),
    (f"{_H} < 10", "cafe", ["// café y arrancamos", "// buenos días"]),
    (f"({_H} == 13 && {_MIN} >= 30)", "hambre", [("// comida en %d min", f"60 - {_MIN}"), "// ya hace hambre"]),
    (f"({_H} == 14 || {_H} == 15)", "come", ["// hora de comer", "// provecho"]),
    (f"({HABIL} && {_H} == 17 && {_MIN} >= 30)", "reloj", [("// salimos en %d min", f"60 - {_MIN}"), "// ya casi…"]),
    (f"({HABIL} && {_H} < 18)", "teclea", ["// chambeando", ("// salimos en %d h", f"18 - {_H}")]),
    (f"({_DIA} == 6 && {_H} >= 18)", "baila", ["// ¡es viernes!", "// ¡por fin!"]),
    (f"{_H} == 22", "bosteza", ["// ya me dio sueño", "// ¿nos dormimos?"]),
    (f"{HABIL}", "juega", ["// ya salimos", "// una partidita"]),
)
POR_DEFECTO = ("juega", ["// finde: a jugar", "// sin pendientes"])


def tocar(w, h, recurso):
    return (f'<PartAnimatedImage x="0" y="0" width="{w}" height="{h}" name="toque_{recurso}">'
            '<AnimationController play="TAP" beforePlaying="HIDE" afterPlaying="HIDE" />'
            f'<AnimatedImage resource="{recurso}" format="WEBP" /></PartAnimatedImage>')


def mascota_xml():
    w, h = 300, 106
    casos = [(POCA, quieto(0, 0, w, h, "triste")),
             # dormido no lo despiertan los avisos; despierto, el sobre se turna: 10 s y 10 s
             (NOCHE, animado(0, 0, w, h, "duerme")),
             (f"{AVISOS} && (floor([SECOND] / 10) % 2) == 0", animado(0, 0, w, h, "mensaje"))]
    casos += [(c, animado(0, 0, w, h, a)) for c, a, _ in CEREBRO[1:]]
    # nombres unicos: con dos "p_teclea" el reloj confundia las ramas y ponia otra animacion
    casos = [(c, x.replace('name="p_', f'name="p{i}_')) for i, (c, x) in enumerate(casos)]
    return ('<Group x="75" y="24" width="300" height="106" name="mascota">\n'
            '            <Variant mode="AMBIENT" target="alpha" value="0" />\n            '
            + segun(casos, animado(0, 0, w, h, POR_DEFECTO[0]))
            # al tocarlo reacciona segun como este
            + segun([(NOCHE, tocar(w, h, "despierta"))], tocar(w, h, "hola")) + '\n        </Group>')


def texto_xml(w, h, contenido, color, tam, fuente="jbmono", extra=""):
    return (f'<PartText x="0" y="0" width="{w}" height="{h}">{extra}<Text align="CENTER">'
            f'<Font family="{fuente}" size="{tam}" color="{color}">{contenido}</Font></Text></PartText>')


def alfa(valor):
    return f'<Transform target="alpha" value="{valor.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")}" />'


def linea_xml(x, y, w, h, normal, tam, fuente):
    """El renglon de la fecha: avisa poca pila o cuantos avisos tienes."""
    cuantos = '<Template>%d avisos nuevos<Parameter expression="[UNREAD_NOTIFICATION_COUNT]" /></Template>'
    avisos = (f'<Group x="0" y="0" width="{w}" height="{h}" name="conAvisos">'
              + segun([("[UNREAD_NOTIFICATION_COUNT] == 1",
                        texto_xml(w, h, "1 aviso nuevo", "#FFC857", tam, fuente, alfa("([SECOND] % 6) < 3 ? 255 : 0")))],
                      texto_xml(w, h, cuantos, "#FFC857", tam, fuente, alfa("([SECOND] % 6) < 3 ? 255 : 0")))
              + f'<Group x="0" y="0" width="{w}" height="{h}" name="sinTurno">'
              + alfa("([SECOND] % 6) < 3 ? 0 : 255") + normal + "</Group></Group>")
    contenido = segun([(POCA, texto_xml(w, h, "poca pila… cárgame", "#FF5252", tam, fuente)), (AVISOS, avisos)], normal)
    return f'<Group x="{x}" y="{y}" width="{w}" height="{h}" name="linea">{contenido}</Group>'


def ranura_xml():
    """El renglon que manda la app (frase de la PC o recordatorio). Sin dato no dibuja nada."""
    app = "mx.local.herramientas/mx.local.herramientas.FraseService"
    # cede su lugar a la fecha unos segundos, y al aviso de poca pila o de notificaciones
    visible = (f"{POCA} || ([SECOND] % 10) < 4 || ({AVISOS} && ([SECOND] % 6) < 3) ? 0 : 255")
    texto = ('<Template>%s<Parameter expression="[COMPLICATION.TEXT]" /></Template>')
    return ('<ComplicationSlot x="45" y="248" width="360" height="38" slotId="0" displayName="frase" '
            'supportedTypes="LONG_TEXT EMPTY" isCustomizable="TRUE">'
            f'<DefaultProviderPolicy primaryProvider="{app}" primaryProviderType="LONG_TEXT" '
            'defaultSystemProvider="EMPTY" defaultSystemProviderType="EMPTY" />'
            '<BoundingBox x="0" y="0" width="360" height="38" />'
            '<Complication type="LONG_TEXT"><Group x="0" y="0" width="360" height="38" name="dePC">'
            '<Variant mode="AMBIENT" target="alpha" value="0" />' + alfa(visible)
            + '<PartDraw x="0" y="0" width="360" height="38"><Rectangle x="0" y="0" width="360" height="38">'
            '<Fill color="#141413" /></Rectangle></PartDraw>'
            + texto_xml(360, 38, texto, "#F0C9A8", 26, "jbmono")
            + '</Group></Complication></ComplicationSlot>')


def linea_claude():
    """La fecha, turnandose con el motivo de lo que esta haciendo la mascota."""
    fecha = ('<Template>// %s %s %s<Parameter expression="[DAY_OF_WEEK_S]" />'
             '<Parameter expression="[DAY]" /><Parameter expression="[MONTH_S]" /></Template>')

    def renglon(i, frases):
        partes = texto_xml(360, 38, fecha, "#8C877D", 28, "jbmono", alfa("([SECOND] % 10) < 4 ? 255 : 0"))
        for k, frase in enumerate(frases):
            if isinstance(frase, tuple):
                frase = f'<Template>{frase[0]}<Parameter expression="{frase[1]}" /></Template>'
            visible = f"(([SECOND] % 10) >= 4 && (floor([SECOND] / 10) % {len(frases)}) == {k}) ? 255 : 0"
            partes += texto_xml(360, 38, frase, "#E8A27F", 27, "jbmono", alfa(visible))
        return f'<Group x="0" y="0" width="360" height="38" name="motivo{i}">{partes}</Group>'

    normal = segun([(c, renglon(i, f)) for i, (c, _, f) in enumerate(CEREBRO)], renglon("Fin", POR_DEFECTO[1]))
    return linea_xml(45, 248, 360, 38, normal, 27, "jbmono") + "\n        " + ranura_xml()


def claude():
    res = RAIZ / "caratula-claude/res/drawable-nodpi"
    fuentes = RAIZ / "caratula-claude/res/font"
    escena_claude(res, fuentes / "jbmono_bold.ttf")
    rutinas_claude(res, fuentes / "jbmono_bold.ttf")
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


def malla():
    yy, xx = np.mgrid[0:108 * S, 0:300 * S].astype(float)
    return xx / S - 150, yy / S - 54


def capa_np(rgb, alfa):
    """Capa de color; los brillos se desvanecen antes de la orilla para que no se vea un recuadro."""
    x, y = malla()
    orilla = np.clip((54 - np.abs(y)) / 11, 0, 1) * np.clip((150 - np.abs(x)) / 24, 0, 1)
    solido = np.clip((alfa - 0.9) * 10, 0, 1)
    a = np.zeros(alfa.shape + (4,), np.uint8)
    a[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    a[..., 3] = np.clip(alfa * np.maximum(orilla ** 1.5, solido) * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(a, "RGBA")


def mezclar(base, color, t):
    return base + (np.array(color, float) - base) * np.clip(t, 0, 1)[..., None]


# ------------------------------------------------ ChatGPT: su logo, un anillo y su bola de voz
def aro(t, logo):
    """El logo limpio con un anillo fino que respira y se recorre."""
    x, y = malla()
    r, ang = np.hypot(x, y), np.arctan2(y, x)
    f = 2 * math.pi * t
    pulso = 0.5 - 0.5 * math.cos(f)
    img = capa_np(np.zeros(x.shape + (3,)) + (16, 163, 127), np.exp(-((r - 20) / (22 + 8 * pulso)) ** 2) * 0.34)
    cola = (ang - f) % (2 * math.pi) / (2 * math.pi)
    linea = np.clip(1.5 - np.abs(r - 46 - 2 * pulso), 0, 1)
    img.alpha_composite(capa_np(np.zeros(x.shape + (3,)) + (150, 240, 214), linea * (0.14 + 0.86 * cola ** 3)))
    lado = int((60 + 3 * pulso) * S)
    marca = logo.resize((lado, lado), Image.LANCZOS).rotate(-60 * suave(t), resample=Image.BICUBIC)
    img.alpha_composite(marca, (150 * S - lado // 2, 54 * S - lado // 2))
    return img.resize((300, 108), Image.LANCZOS)


def orbe(t):
    """La bola de voz, en el verde de ChatGPT."""
    x, y = malla()
    r, ang = np.hypot(x, y), np.arctan2(y, x)
    f = 2 * math.pi * t
    pulso = 0.5 + 0.5 * math.sin(2 * f)
    borde = 44 + 2 * pulso + 1.5 * np.sin(3 * ang + f) + np.sin(5 * ang - 2 * f)
    dentro = np.clip((borde - r) * 1.8, 0, 1)
    u = x / 26 + 0.7 * np.sin(y / 17 + f) + 0.35 * np.sin(y / 8 - 2 * f)
    v = y / 26 + 0.7 * np.cos(x / 19 - f) + 0.35 * np.cos(x / 9 + f)
    nube = 0.5 + 0.28 * np.sin(1.7 * u + f) * np.cos(1.3 * v - f) + 0.22 * np.sin(2.6 * (u + v) - 2 * f)
    rgb = np.zeros(x.shape + (3,)) + (13, 138, 106)
    rgb = mezclar(rgb, (52, 205, 160), (nube - 0.3) * 2.2)
    rgb = mezclar(rgb, (228, 255, 244), (nube - 0.58) * 2.8)
    rgb = mezclar(rgb, (196, 248, 228), (y + 6) / -34 * 0.65)
    rgb = mezclar(rgb, (6, 84, 66), (r / 44 - 0.72) * 1.6)
    resplandor = np.exp(-np.clip(r - borde, 0, None) / (7 + 4 * pulso)) * 0.48 * (1 - dentro)
    img = capa_np(np.zeros(x.shape + (3,)) + (25, 201, 156), resplandor)
    img.alpha_composite(capa_np(rgb, dentro))
    return img.resize((300, 108), Image.LANCZOS)


def chat_estado(t, logo, triste_):
    """Con avisos (un brinquito y su globito) o triste sin pila."""
    img = Image.new("RGBA", (300 * S, 108 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = 150
    cy = 62 if triste_ else 56 - 4 * abs(math.sin(2 * math.pi * t))

    def disco(x, y, r, color):
        d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=color)

    disco(cx, cy, 38, (92, 104, 100, 255) if triste_ else (16, 163, 127, 255))
    marca = logo.resize((60 * S, 60 * S), Image.LANCZOS)
    if triste_:
        marca.putalpha(marca.getchannel("A").point(lambda v: int(v * 0.55)))
    img.alpha_composite(marca, (cx * S - 30 * S, int(cy * S) - 30 * S))
    d = ImageDraw.Draw(img)
    if triste_:
        d.polygon([((cx - 33) * S, (cy + 8) * S), ((cx - 38) * S, (cy + 18) * S), ((cx - 28) * S, (cy + 18) * S)],
                  fill=(143, 182, 229, 255))
        disco(cx - 33, cy + 19, 5, (143, 182, 229, 255))
    else:
        disco(cx + 30, cy - 28, 10 + 1.5 * math.sin(4 * math.pi * t), (255, 82, 82, 255))
    return img.resize((300, 108), Image.LANCZOS)


def escena_chatgpt(res):
    logo = Image.open(RAIZ / "logo_chatgpt.png").convert("RGBA")
    guardar([voz(n, 60, logo) for n in range(60)], res / "voz.webp", 67)
    guardar([aro(n / 60, logo) for n in range(60)], res / "aro.webp", 83)
    guardar([orbe(n / 60) for n in range(60)], res / "orbe.webp", 83)
    guardar([chat_estado(n / 30, logo, False) for n in range(30)], res / "avisos.webp", 67)
    chat_estado(0, logo, True).save(res / "triste.png")


def logo_chatgpt():
    return ('\n        <Group x="75" y="24" width="300" height="108" name="logoVivo">\n'
            '            <Variant mode="AMBIENT" target="alpha" value="0" />\n            '
            + escenas_xml(300, 108, ["voz", "aro", "orbe"], "avisos", "triste") + '\n        </Group>')


# ------------------------------------------------ Gemini: SU estrella y SUS colores, nada mas viva
GEMINI = ((66, 133, 244), (155, 114, 203), (217, 101, 112))


def chispa(t, marca, estado):
    img = Image.new("RGBA", (300 * S, 108 * S), (0, 0, 0, 0))
    f = 2 * math.pi * t
    pulso = 0.5 - 0.5 * math.cos(f)
    original = marca.resize((88 * S, 88 * S), Image.LANCZOS)
    estrella = original

    def poner(c, x, y, fuerza=1.0):
        if fuerza < 1:
            c = c.copy()
            c.putalpha(c.getchannel("A").point(lambda v: int(v * max(0.0, fuerza))))
        img.alpha_composite(c, (int(x * S - c.width / 2), int(y * S - c.height / 2)))

    if estado == "giro":  # un cuarto de vuelta suave: gira la figura, el degradado se queda
        forma = original.getchannel("A").rotate(-90 * suave((t - 0.3) / 0.4), resample=Image.BICUBIC)
        # el color se extiende fuera de la figura para que al girar no salgan puntas negras
        px = np.array(original, float)
        peso = px[..., 3] > 200
        yy, xx = np.mgrid[0:px.shape[0], 0:px.shape[1]].astype(float)
        base = np.stack([xx[peso], yy[peso], np.ones(peso.sum())], axis=1)
        plano = np.linalg.lstsq(base, px[..., :3][peso], rcond=None)[0]
        rgb = np.stack([xx, yy, np.ones_like(xx)], axis=-1) @ plano
        rgb = np.clip(rgb, px[..., :3][peso].min(0), px[..., :3][peso].max(0))
        estrella = Image.fromarray(rgb.astype(np.uint8)).convert("RGBA")
        estrella.putalpha(forma)
    elif estado == "colores":  # el mismo azul, morado y rosa recorriendo la estrella
        lado = original.width
        yy, xx = np.mgrid[0:lado, 0:lado].astype(float) / lado - 0.5
        pos = (xx * math.cos(f + math.pi / 4) + yy * math.sin(f + math.pi / 4)) * 1.5 + 0.5
        rgb = np.stack([np.interp(pos, (0, 0.5, 1), [c[i] for c in GEMINI]) for i in range(3)], axis=-1)
        estrella = Image.fromarray(rgb.astype(np.uint8)).convert("RGBA")
        estrella.putalpha(original.getchannel("A"))
    escala = {"triste": 0.76, "avisos": 1.0}.get(estado, 0.97 + 0.07 * pulso)
    if escala != 1.0:
        lado = int(original.width * escala)
        estrella = estrella.resize((lado, lado), Image.LANCZOS)

    if estado == "triste":
        gris = estrella.convert("L").convert("RGBA")
        gris.putalpha(estrella.getchannel("A").point(lambda v: int(v * 0.65)))
        poner(gris, 150, 60)
        d = ImageDraw.Draw(img)
        d.polygon([(122 * S, 68 * S), (117 * S, 78 * S), (127 * S, 78 * S)], fill=(143, 182, 229, 255))
        d.ellipse((117 * S, 74 * S, 127 * S, 84 * S), fill=(143, 182, 229, 255))
        return img.resize((300, 108), Image.LANCZOS)

    mesa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    mesa.alpha_composite(estrella, (150 * S - estrella.width // 2, 54 * S - estrella.height // 2))
    halo = mesa.filter(ImageFilter.GaussianBlur(8 * S))
    halo.putalpha(halo.getchannel("A").point(lambda v: int(v * (0.35 + 0.5 * pulso))))
    img.alpha_composite(halo)
    poner(estrella, 150, 54)
    if estado == "avisos":
        r = 10 + 1.5 * math.sin(2 * f)
        ImageDraw.Draw(img).ellipse(((184 - r) * S, (26 - r) * S, (184 + r) * S, (26 + r) * S), fill=(255, 82, 82, 255))
    else:  # chispitas a los lados
        for k, (x, y) in enumerate(((92, 34), (210, 78), (86, 78), (214, 28))):
            brillo = max(0.0, math.sin(f + k * math.pi / 2))
            if brillo > 0.05:
                chico = estrella.resize((int((8 + 10 * brillo) * S),) * 2, Image.LANCZOS)
                poner(chico, x, y, brillo)
    return img.resize((300, 108), Image.LANCZOS)


def escena_gemini(res, marca):
    marca = marca.convert("RGBA")
    for nombre, total in (("respira", 60), ("giro", 60), ("colores", 60), ("avisos", 30)):
        guardar([chispa(n / total, marca, nombre) for n in range(total)], res / f"{nombre}.webp", 67)
    chispa(0, marca, "triste").save(res / "triste.png")


def logo_gemini():
    return ('\n        <Group x="75" y="24" width="300" height="108" name="logoVivo">\n'
            '            <Variant mode="AMBIENT" target="alpha" value="0" />\n            '
            + escenas_xml(300, 108, ["respira", "giro", "colores"], "avisos", "triste") + '\n        </Group>')


if __name__ == "__main__":
    claude()
    print("listo")

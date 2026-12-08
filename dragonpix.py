"""Caratula Dragon pixel: un dragon dibujado por piezas, para que respire, eche humo y bata las alas.

La rejilla es de 90 x 90 y cada cuadro mide 5 puntos de la caratula.
"""
import math
import random
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import dragon as comun  # condiciones, mensajes y ayudas de XML
from dragon import (AGITADO, APPS, BAJA, CARGA, CHAT, COME, DESPIERTO, DUERME, H, OCULTO, PASOS, S, BAT, VIVO,
                    cambio, grupo, imagen, mensajes, texto, visible)
import disenos
import escenas
from tocables import DESTINO as TOCAR

RAIZ = Path(__file__).parent
DESTINO = RAIZ / "caratula-dragonpix"
RES = DESTINO / "res/drawable-nodpi"
N, C = 90, 5
T = "[SECOND_MILLISECOND]"
DY = 3  # cuadros que baja el dragon


def bajar(img, puntos):
    movida = Image.new("RGBA", img.size, (0, 0, 0, 0))
    movida.paste(img, (0, puntos))
    return movida

# contorno, sombra, medio, luz
ESCAMA = ("#1B0710", "#5C1220", "#9E1F2C", "#E0483A")
ALA = ("#1B0710", "#2E0B1E", "#57122E", "#8E2038")
VIENTRE = ("#3A1A08", "#A85A14", "#E69A2A", "#FFD76A")
CUERNO = ("#2A1D12", "#8C7358", "#D8C29A", "#FFF1D0")
CORAL = "#D97757"


def nuevo():
    return Image.new("RGBA", (N, N), (0, 0, 0, 0))


def poligono(*puntos):
    m = Image.new("1", (N, N), 0)
    ImageDraw.Draw(m).polygon(puntos, fill=1, outline=1)
    return m


def elipse(cx, cy, rx, ry):
    m = Image.new("1", (N, N), 0)
    ImageDraw.Draw(m).ellipse((cx - rx, cy - ry, cx + rx, cy + ry), fill=1)
    return m


def cinta(puntos, anchos):
    """Cuerpo alargado (cuello, cola): circulos a lo largo de una curva."""
    m = Image.new("1", (N, N), 0)
    d = ImageDraw.Draw(m)
    p0, p1, p2, p3 = puntos
    for i in range(101):
        t = i / 100
        u = 1 - t
        x, y = (u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * e
                for a, b, c, e in zip(p0, p1, p2, p3))
        r = anchos[0] + (anchos[1] - anchos[0]) * t
        d.ellipse((x - r, y - r, x + r, y + r), fill=1)
    return m


def unir(*mascaras):
    m = mascaras[0]
    for otra in mascaras[1:]:
        m = ImageChops.logical_or(m, otra)
    return m


def sombrear(img, mascara, paleta, escamas=True, contorno=True):
    """Pinta una forma: contorno, luz arriba, sombra abajo y textura de escamas."""
    m = mascara.load()
    px = img.load()

    def dentro(x, y):
        return 0 <= x < N and 0 <= y < N and m[x, y]

    if contorno:
        for y in range(N):
            for x in range(N):
                if not dentro(x, y) and any(dentro(x + a, y + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                    px[x, y] = tuple(bytes.fromhex(paleta[0][1:])) + (255,)
    for y in range(N):
        for x in range(N):
            if not dentro(x, y):
                continue
            if not dentro(x, y - 1) or not dentro(x - 1, y - 1):
                tono = 3
            elif not dentro(x, y + 2) or not dentro(x + 2, y + 1):
                tono = 1
            elif escamas and ((x + (y // 2) * 2) % 4 == 0 and y % 2 == 0):
                tono = 1
            elif escamas and ((x + (y // 2) * 2) % 4 == 1 and y % 2 == 1):
                tono = 3 if (x * 7 + y * 3) % 11 == 0 else 2
            else:
                tono = 2
            px[x, y] = tuple(bytes.fromhex(paleta[tono][1:])) + (255,)
    return img


def punto(img, x, y, color):
    if 0 <= x < N and 0 <= y < N:
        img.putpixel((x, y), tuple(bytes.fromhex(color[1:])) + (255,))


def linea(img, puntos, color, ancho=1):
    ImageDraw.Draw(img).line(puntos, fill=color, width=ancho)


# ------------------------------------------------------------------ piezas del dragon
def ala(lado):
    """lado -1 izquierda, 1 derecha; nace en el lomo y se abre hacia arriba."""
    def p(dx, y):
        return (45 + lado * dx, y)
    img = nuevo()
    membrana = poligono(p(5, 48), p(14, 33), p(27, 24), p(42, 31), p(37, 36), p(41, 49), p(32, 46), p(32, 59),
                        p(23, 53), p(18, 63), p(13, 55), p(7, 60))
    sombrear(img, membrana, ALA, escamas=False)
    for destino in (p(41, 49), p(32, 59), p(18, 63)):
        linea(img, [p(27, 25), destino], ESCAMA[1])
    linea(img, [p(5, 48), p(14, 34), p(27, 24), p(42, 31)], ESCAMA[2], 2)
    linea(img, [p(6, 46), p(14, 33), p(27, 23)], ESCAMA[3])
    for x, y in (p(27, 22), p(28, 21), p(42, 31)):  # garra del ala
        punto(img, x, y, CUERNO[2])
    return img


def cola():
    img = nuevo()
    forma = cinta(((55, 64), (78, 66), (72, 80), (30, 73)), (6.5, 1.6))
    sombrear(img, forma, ESCAMA)
    sombrear(img, poligono((31, 73), (23, 68), (25, 73), (21, 76), (31, 76)), CUERNO, escamas=False)
    for x, y in ((66, 68), (66, 74), (58, 77), (49, 77), (40, 75)):
        sombrear(img, poligono((x - 1, y), (x + 2, y - 4), (x + 3, y)), CUERNO, escamas=False)
    return img


def cuerpo():
    img = nuevo()
    sombrear(img, unir(elipse(46, 60, 14, 11), elipse(56, 63, 9, 9)), ESCAMA)
    for x0, y0 in ((33, 62), (51, 63)):  # patas delanteras
        pata = unir(poligono((x0, y0), (x0 + 6, y0), (x0 + 5, y0 + 10), (x0 + 1, y0 + 10)),
                    elipse(x0 + 2, y0 + 10, 4, 2))
        sombrear(img, pata, ESCAMA)
        for i in range(3):
            punto(img, x0 - 2 + i * 3, y0 + 12, CUERNO[3])
            punto(img, x0 - 2 + i * 3, y0 + 13, CUERNO[1])
    pecho = elipse(43, 61, 7, 10)
    sombrear(img, pecho, VIENTRE, escamas=False)
    for y in range(54, 71, 3):
        for x in range(36, 51):
            if pecho.getpixel((x, y)):
                punto(img, x, y, VIENTRE[1])
    return img


def cuello():
    img = nuevo()
    forma = cinta(((46, 40), (57, 43), (50, 51), (45, 57)), (4.5, 7.5))
    sombrear(img, forma, ESCAMA)
    frente = cinta(((43, 43), (49, 46), (45, 52), (41, 57)), (1.6, 3.4))
    frente = ImageChops.logical_and(frente, forma)
    sombrear(img, frente, VIENTRE, escamas=False, contorno=False)
    for y in range(43, 61, 3):
        for x in range(36, 56):
            if frente.getpixel((x, y)):
                punto(img, x, y, VIENTRE[1])
    for x, y in ((52, 40), (55, 45), (55, 50), (53, 55)):  # espinas
        sombrear(img, poligono((x - 1, y), (x + 4, y - 2), (x, y + 3)), CUERNO, escamas=False)
    return img


def cabeza(boca_abierta=False):
    """De perfil, mirando a la izquierda."""
    img = nuevo()
    # cuernos y crestas por detras
    sombrear(img, poligono((46, 30), (54, 26), (63, 23), (58, 28), (51, 34)), CUERNO, escamas=False)
    sombrear(img, poligono((48, 35), (57, 32), (64, 33), (56, 36), (49, 39)), CUERNO, escamas=False)
    sombrear(img, poligono((42, 29), (45, 25), (51, 23), (47, 26), (47, 30)), CUERNO, escamas=False)
    sombrear(img, poligono((47, 39), (55, 40), (49, 42), (53, 45), (46, 43)), ESCAMA, escamas=False)
    if boca_abierta:
        interior = poligono((29, 39), (46, 38), (47, 41), (33, 47))
        sombrear(img, interior, ("#1B0710", "#B3260E", "#FF7A1C", "#FFD34A"), escamas=False, contorno=False)
        sombrear(img, poligono((32, 46), (37, 44), (47, 40), (49, 43), (43, 47), (35, 49)), ESCAMA)
        for x in (33, 36, 39):
            punto(img, x, 45, "#FFFFFF")
    else:
        sombrear(img, poligono((31, 39), (46, 38), (49, 40), (43, 43), (34, 42)), ESCAMA)
    arriba = poligono((28, 37), (29, 34), (33, 33), (37, 32), (40, 29), (46, 28), (50, 31), (51, 36), (47, 39),
                      (30, 39))
    sombrear(img, arriba, ESCAMA)
    for x in (30, 33, 36, 39, 42):  # colmillos
        punto(img, x, 40, "#FFF6E0")
    punto(img, 31, 41, "#FFF6E0")
    punto(img, 31, 35, "#1B0710")  # nariz
    punto(img, 32, 35, "#1B0710")
    sombrear(img, poligono((36, 31), (44, 30), (47, 32), (41, 32)), ESCAMA, escamas=False)  # ceja
    return img


def ojo(tipo):
    img = nuevo()
    if tipo == "cerrado":
        linea(img, [(39, 34), (44, 34)], "#1B0710")
        linea(img, [(40, 35), (43, 35)], ESCAMA[1])
        return img
    fuera, dentro = ("#FF2A1A", "#FFC0A0") if tipo == "rojo" else ("#FFB000", "#FFF3A0")
    linea(img, [(39, 33), (44, 33)], "#1B0710")
    linea(img, [(39, 34), (43, 34)], fuera)
    linea(img, [(40, 35), (42, 35)], fuera)
    punto(img, 40, 34, dentro)
    punto(img, 42, 34, "#1B0710")
    punto(img, 42, 35, "#1B0710")
    return img


def humo(r):
    img = nuevo()
    d = ImageDraw.Draw(img)
    cx = cy = 20
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(176, 170, 182, 235))
    if r > 1:
        d.ellipse((cx - r + 1, cy - r + 1, cx, cy), fill=(226, 222, 232, 245))
    return img


def brasa(color):
    img = nuevo()
    punto(img, 20, 20, color)
    return img


def chico(ojos="abiertos", brazo=False):
    """El muñequito de Claude Code, sentado en el hombro."""
    img = nuevo()
    d = ImageDraw.Draw(img)

    def r(x, y, w, h, color=CORAL):
        d.rectangle((55 + x, 46 + y, 55 + x + w - 1, 46 + y + h - 1), fill=color)

    r(2, 0, 10, 7)
    r(0, 3, 2, 2)
    r(12, 1 if brazo else 3, 2, 2)
    for x in (3, 5, 8, 10):
        r(x, 7, 1, 2)
    for x in (4, 9):
        if ojos == "abiertos":
            r(x, 2, 1, 2, "#141413")
        else:
            r(x - 1, 3, 3, 1, "#141413")
    silueta = img.getchannel("A")
    borde = Image.new("RGBA", img.size, (27, 7, 16, 0))
    borde.putalpha(silueta.filter(ImageFilter.MaxFilter(3)))
    return Image.alpha_composite(borde, img)


# ------------------------------------------------------------------ animacion cuadro por cuadro
def girar(img, angulo, pivote):
    """Gira una pieza sin emborronar los cuadritos."""
    grande = img.resize((N * 8, N * 8), Image.NEAREST)
    grande = grande.rotate(angulo, resample=Image.NEAREST, center=(pivote[0] * 8, pivote[1] * 8))
    return grande.resize((N, N), Image.NEAREST)


def correr(img, dx, dy):
    movida = Image.new("RGBA", img.size, (0, 0, 0, 0))
    movida.paste(img, (dx, dy))
    return movida


def iluminar(img, luz):
    """Canto de luz del astro (arriba derecha) y de la lava (abajo izquierda)."""
    a = np.array(img, float)
    lleno = a[..., 3] > 0

    def vecino_vacio(dx, dy):
        return lleno & ~np.roll(lleno, (-dy, -dx), axis=(0, 1))

    for mascara, color, fuerza in ((vecino_vacio(1, -1) | vecino_vacio(0, -1), luz, 0.7),
                                   (vecino_vacio(-1, 1) | vecino_vacio(0, 1), (255, 110, 20), 0.55)):
        a[mascara, :3] = a[mascara, :3] * (1 - fuerza) + np.array(color, float) * fuerza
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def pose(piezas, t, momento, dormido=False, cierra=False, boca=False, asoma=False):
    """El dragon completo en el instante t (0..1) de un aleteo."""
    onda = math.sin(2 * math.pi * t)
    aleteo = onda * (3 if dormido else 13)
    sube = 0 if dormido else (1 if math.sin(2 * math.pi * t - 1.2) > 0.35 else 0)
    baja = (3 if dormido else 0) + (1 if math.sin(2 * math.pi * t) < -0.3 else 0)
    img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    img.alpha_composite(girar(piezas["ala_izq"], -aleteo, (40, 48)))
    img.alpha_composite(girar(piezas["ala_der"], aleteo, (50, 48)))
    img.alpha_composite(girar(piezas["cola"], math.sin(2 * math.pi * t + 1.6) * 4, (56, 64)))
    img.alpha_composite(piezas["cuerpo"])
    cara = Image.alpha_composite(piezas["cuello"], cabeza(True) if boca else piezas["cabeza"])
    ojo_n = "ojo_cerrado" if (cierra or (dormido and not asoma)) else "ojo_abierto"
    cara.alpha_composite(piezas[ojo_n])
    img.alpha_composite(correr(cara, 0, baja - sube))
    img = bajar(iluminar(img, escenas.TONOS[momento][4]), DY)
    return img, (baja - sube)


def adornos(img, t, momento, dormido, desplaza):
    """Humo de la nariz, brasas que suben, brillo del ojo y de la panza."""
    capa = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for k in range(4):
        edad = (t + k / 4) % 1.0
        x = 29 - 17 * edad + 2.2 * math.sin(edad * 7 + k)
        y = 34 + DY + desplaza - 17 * edad
        r = 0.8 + 2.6 * edad
        gris = int(170 + 60 * edad)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(gris - 12, gris - 12, gris, int(220 * (1 - edad))))
    if not dormido:
        azar = random.Random(7)
        for i in range(30):
            bx, by, fase = azar.uniform(4, 86), azar.uniform(52, 88), azar.random()
            edad = (t + fase) % 1.0
            px, py = int(bx + 2 * math.sin(edad * 6.3 + fase * 9)), int(by - 36 * edad)
            fuerza = min(1.0, math.sin(math.pi * edad) * 1.5)
            if i % 3 == 0:  # bolita de fuego: halo, centro claro y estela
                d.rectangle((px - 1, py, px + 2, py + 1), fill=(255, 90, 0, int(150 * fuerza)))
                d.rectangle((px, py - 1, px + 1, py + 2), fill=(255, 90, 0, int(150 * fuerza)))
                d.rectangle((px, py, px + 1, py + 1), fill=(255, 200, 60, int(255 * fuerza)))
                d.point((px, py), fill=(255, 250, 210, int(255 * fuerza)))
                d.point((px, py + 3), fill=(255, 100, 0, int(170 * fuerza)))
            else:
                tono = (255, 220, 90) if fase > 0.6 else (255, 130, 20)
                d.point((px, py), fill=tono + (int(255 * fuerza),))
                d.point((px, py + 1), fill=(220, 60, 0, int(140 * fuerza)))
    img.alpha_composite(capa)
    if not dormido:
        brillo = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        ox, oy = 41, 34 + DY + desplaza
        pulso = 0.6 + 0.4 * math.sin(2 * math.pi * t * 2)
        b = ImageDraw.Draw(brillo)
        b.ellipse((ox - 3, oy - 2, ox + 3, oy + 2), fill=(255, 170, 0, int(60 * pulso)))
        b.ellipse((36, 54 + DY, 50, 68 + DY), fill=(255, 150, 20, int(45 * (0.5 + 0.5 * math.sin(2 * math.pi * t)))))
        img.alpha_composite(brillo)
    return img


def grande(img):
    return img.resize((N * C, N * C), Image.NEAREST)


def bucle(piezas, nombre, momento, dormido=False):
    total = 24
    cuadros = []
    for n in range(total):
        img, desplaza = pose(piezas, n / total, momento, dormido, cierra=not dormido and n in (15, 16),
                             asoma=dormido and n in (17, 18, 19, 20))
        if dormido:
            img = Image.fromarray((np.array(img, float) * (0.72, 0.72, 0.8, 1)).astype(np.uint8), "RGBA")
        cuadros.append(grande(adornos(img, n / total, momento, dormido, desplaza)))
    cuadros[0].save(RES / f"{nombre}.webp", save_all=True, append_images=cuadros[1:],
                    duration=200 if dormido else 95, loop=0, lossless=True, method=3)
    return cuadros


def despertar(piezas):
    """Sale de la sombra: primero se encienden los ojos."""
    cuerpo_, _ = pose(piezas, 0, "noche")
    lleno = np.array(cuerpo_)[..., 3] > 0
    cuadros = []
    azar = np.random.default_rng(2).random((N, N))
    total = 13
    for n in range(total):
        t = n / (total - 1)
        capa = np.zeros((N, N, 4), np.uint8)
        capa[lleno & (azar > max(0.0, (t - 0.3) / 0.62))] = (4, 2, 6, 255)   # la sombra se deshace en cuadritos
        img = Image.fromarray(capa, "RGBA")
        if n < total - 2:
            d = ImageDraw.Draw(img)
            r = 1 + int(3 * math.sin(math.pi * min(1.0, t * 1.2)))
            ox, oy = 41, 34 + DY
            d.ellipse((ox - r - 2, oy - r, ox + r + 2, oy + r), fill=(255, 140, 0, 110))
            d.line((39, oy, 43, oy), fill=(255, 240, 150, 255))
            d.line((40, oy + 1, 42, oy + 1), fill=(255, 190, 20, 255))
        cuadros.append(grande(img))
    cuadros[-1] = Image.new("RGBA", (N * C, N * C), (0, 0, 0, 0))
    cuadros[0].save(RES / "despertar.webp", save_all=True, append_images=cuadros[1:], duration=80, loop=1,
                    lossless=True, method=3)


def llamarada(piezas):
    """Al tocarlo: escupe hacia ti hasta llenar la pantalla."""
    estallido = escenas.Estallido(N, (30, 43 + DY), semilla=8)
    guion = [(8, 0.9), (13, 1.0), (19, 1.0), (24, 1.05), (31, 1.1), (42, 1.15), (56, 1.2), (72, 1.2), (88, 1.15),
             (104, 1.1), (112, 1.0), (112, 0.86), (108, 0.72), (100, 0.58), (90, 0.45), (76, 0.33), (60, 0.22),
             (0, 0), (0, 0), (0, 0)]
    cuadros = []
    for n, (radio, fuerza) in enumerate(guion):
        lienzo = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        if n < len(guion) - 2:
            cara, _ = pose(piezas, 0, "dia", boca=True)
            solo = np.array(cara)
            solo[:, 56:] = 0          # solo cabeza y cuello: lo demas sigue aleteando debajo
            solo[56 + DY:] = 0
            lienzo.alpha_composite(Image.fromarray(solo, "RGBA"))
        if radio:
            # primero un chorro que sale del hocico; luego crece hacia ti y sube
            estallido.boca = (max(14, 29 - radio * 0.75), 45 + DY + min(radio, 30) * 0.12 - max(0, n - 9) * 5)
            calor = np.round(estallido.calor(n, radio, fuerza) * 7) / 7   # en escalones, como pixel art
            if n < 4:  # al principio no puede ir detras del hocico
                calor[:, 31:] = 0
            lienzo.alpha_composite(escenas.colorear_fuego(calor))
        cuadros.append(grande(lienzo))
    cuadros[0].save(RES / "fuego.webp", save_all=True, append_images=cuadros[1:], duration=85, loop=1,
                    lossless=True, method=3)
    return cuadros


def cabeza_sola(piezas, **k):
    cara, _ = pose(piezas, 0, "noche", **k)
    solo = np.array(cara)
    solo[:, 56:] = 0
    solo[44 + DY:] = 0
    return Image.fromarray(solo, "RGBA")


def guardar_reaccion(cuadros, nombre):
    cuadros[-1] = Image.new("RGBA", (N, N), (0, 0, 0, 0))
    grandes = [grande(c) for c in cuadros]
    grandes[0].save(RES / f"{nombre}.webp", save_all=True, append_images=grandes[1:], duration=90, loop=1,
                    lossless=True, method=3)


def reacciones(piezas):
    """Ademas del fuego: poder (rayos), cariño (corazones) y bufido (aros de humo)."""
    rnd = random.Random(14)
    rayos = []
    for x0 in (8, 24, 66, 82):
        puntos = [(x0, 4)]
        while puntos[-1][1] < 76:
            x, y = puntos[-1]
            puntos.append((x + rnd.randint(-6, 6), y + rnd.randint(5, 9)))
        rayos.append(puntos)
    cuadros = []
    for n in range(24):
        c = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        for k, puntos in enumerate(rayos):
            if (n + k * 3) % 7 < 2 and 1 < n < 21:
                d.line(puntos, fill=(120, 170, 255, 255), width=3)
                d.line(puntos, fill=(255, 255, 255, 255), width=1)
        for k in range(3):
            edad = (n - 4 - k * 4) / 12
            if 0 < edad < 1:
                r = 8 + 56 * edad
                d.ellipse((45 - r, 52 - r, 45 + r, 52 + r), outline=(255, 150, 40, int(255 * (1 - edad))), width=2)
        if n in (6, 7, 16):
            d.rectangle((0, 0, N, N), fill=(210, 228, 255, 120 if n != 7 else 60))
        cuadros.append(c)
    guardar_reaccion(cuadros, "poder")

    forma = ("0110110", "1111111", "1111111", "0111110", "0011100", "0001000")
    vuelan = [(rnd.uniform(8, 74), rnd.uniform(42, 66), rnd.random()) for _ in range(12)]
    cuadros = []
    feliz = cabeza_sola(piezas, cierra=True)
    for n in range(28):
        t = n / 27
        c = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        if 0 < n < 24:
            c.alpha_composite(feliz)
        d = ImageDraw.Draw(c)
        for x, y, fase in vuelan:
            edad = (t - fase * 0.45) / 0.55
            if 0 < edad < 1:
                px, py = int(x + 3 * math.sin(edad * 7 + fase * 9)), int(y - 34 * edad)
                a = int(255 * min(1.0, math.sin(math.pi * edad) * 1.7))
                for fy, fila in enumerate(forma):
                    for fx, v in enumerate(fila):
                        if v == "1":
                            d.point((px + fx, py + fy), fill=(255, 70, 110, a))
                d.point((px + 1, py + 1), fill=(255, 210, 220, a))
        cuadros.append(c)
    guardar_reaccion(cuadros, "carino")

    cuadros = []
    for n in range(24):
        c = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        d = ImageDraw.Draw(c)
        for k in range(4):
            edad = (n - k * 3) / 13
            if 0 < edad < 1:
                x, y, r = 27 - 18 * edad, 40 + DY - 16 * edad, 2 + 11 * edad
                d.ellipse((x - r * 0.8, y - r, x + r * 0.8, y + r), outline=(222, 218, 232, int(255 * (1 - edad))),
                          width=2)
        cuadros.append(c)
    guardar_reaccion(cuadros, "bufido")


# ------------------------------------------------------------------ colocacion
PIEZAS = {}


def guardar(nombre, img, ampliar=True):
    if ampliar:
        img = bajar(img, DY).resize((N * C, N * C), Image.NEAREST)
    caja = img.getbbox()
    img.crop(caja).save(RES / f"{nombre}.png", optimize=True)
    PIEZAS[nombre] = (caja[0], caja[1], caja[2] - caja[0], caja[3] - caja[1])


def pieza(nombre, extra="", dx=0, dy=0, pivote=None, etiqueta=None):
    x, y, w, h = PIEZAS[nombre]
    giro = ""
    if pivote:
        giro = f' pivotX="{(pivote[0] * C - x) / w:.3f}" pivotY="{((pivote[1] + DY) * C - y) / h:.3f}"'
    return (f'<Group x="{x + dx}" y="{y + dy}" width="{w}" height="{h}" name="{etiqueta or "g_" + nombre}"{giro}>'
            f'{extra}{imagen(nombre, w, h)}</Group>')


def mover(nombre, expresion_y, interior):
    return grupo(nombre, 0, 0, 450, 450, interior, cambio("y", expresion_y))


def animada(recurso, control):
    return (f'<PartAnimatedImage x="0" y="0" width="448" height="448" name="p_{recurso}">'
            f'<AnimationController {control} /><AnimatedImage resource="{recurso}" format="WEBP" />'
            '</PartAnimatedImage>')


def escena():
    siempre = 'play="ON_VISIBLE" repeat="TRUE" beforePlaying="FIRST_FRAME" afterPlaying="FIRST_FRAME"'
    e = [comun.por_momento([("duerme", DUERME, animada("sueno", siempre)), ("sinPila", BAJA, imagen("quieto"))],
                           lambda m: animada("viva_" + m, siempre))]
    e.append(grupo("despierta", 0, 0, 448, 448,
                   animada("despertar", 'play="ON_VISIBLE" beforePlaying="HIDE" afterPlaying="HIDE"'),
                   visible(VIVO)))
    e.append(grupo("latido", 0, 0, 450, 450, pieza("brillo_pecho"), visible(COME, f"({S} % 2) == 0 ? 220 : 40")))
    negro = ('<PartDraw x="0" y="0" width="450" height="450"><Rectangle x="0" y="0" width="450" height="450">'
             '<Fill color="#000000" /></Rectangle></PartDraw>')
    e.append(grupo("penumbra", 0, 0, 450, 450, negro, visible(BAJA, "120")))

    amigo = (pieza("chico", visible(f"({VIVO} && (({S} % 9) != 4) && (({S} % 11) > 1))"))
             + pieza("chico_saluda", visible(f"({VIVO} && (({S} % 11) <= 1))"))
             + pieza("chico_dormido",
                     visible(f"({DUERME} || {BAJA} || ({VIVO} && (({S} % 9) == 4) && (({S} % 11) > 1)))")))
    e.append(grupo("amigo", 0, 0, 450, 450, amigo))
    for i, (zx, zy, tam) in enumerate(((340, 220, 17), (354, 204, 21), (372, 184, 26))):
        e.append(grupo(f"z{i}", zx, zy, 30, 32, texto(30, 32, "z", tam, "#AFC4FF", "jbmono"),
                       visible(f"({DUERME} && (({S} % 4) > {i}))")))

    e.append(grupo("reaccion", 0, 0, 448, 448, comun.reaccion(448), visible(f"({DUERME} || {VIVO})")))
    return e


def xml(medidas):
    dragon = escena()
    dragon.append(grupo("tocaChico", 272, 244, 80, 50, f'<Launch target="{CHAT}" />'))

    globo = ('<PartDraw x="0" y="0" width="150" height="40">'
             '<Rectangle x="1" y="1" width="148" height="30"><Fill color="#E6141413" />'
             '<Stroke color="#D97757" thickness="3" /></Rectangle>'
             '<Rectangle x="96" y="32" width="5" height="5"><Fill color="#D97757" /></Rectangle></PartDraw>')
    dichos = "".join(grupo(f"dice{i}", 0, 2, 150, 28, texto(150, 28, d, 18, "#F4EEE2", "jbmono"), visible(c))
                     for i, (d, c) in enumerate(mensajes()))
    burbuja = grupo("globo", 272, 208, 150, 40,
                    grupo("aRatos", 0, 0, 150, 40, globo + dichos, visible(f"(({S} % 15) < 7)")))

    mundo = comun.por_momento([("duerme", DUERME, imagen("fondo_noche"))], lambda m: imagen("fondo_" + m))
    partes = [disenos.escena(medidas, "\n            ".join(dragon), burbuja,
                             'pivotX="0.5" pivotY="0.5" scaleX="0.72" scaleY="0.72"', fondo=mundo, y_detras=96)]
    x, y, w, h = PIEZAS["ojo_abierto"]
    partes.append(grupo("acecha", x, y, w, h, imagen("ojo_abierto", w, h),
                        '<Variant mode="AMBIENT" target="alpha" value="255" />' + visible("(0 == 1)")))
    boton = ('<PartDraw x="0" y="0" width="90" height="28"><Rectangle x="1" y="1" width="88" height="26">'
             '<Fill color="#C0000000" /><Stroke color="#8A4A22" thickness="3" /></Rectangle></PartDraw>'
             + grupo("letraApps", 0, 2, 90, 24, texto(90, 24, "apps", 18, "#FFD9B0", "jbmono")))
    partes.append(grupo("botonApps", 180, 414, 90, 28, f'<Launch target="{APPS}" />' + OCULTO + boton))

    return ('<?xml version="1.0" encoding="utf-8"?>\n<WatchFace width="450" height="450">\n'
            '    <Metadata key="CLOCK_TYPE" value="DIGITAL" />\n'
            '    <Metadata key="PREVIEW_TIME" value="10:10:00" />\n'
            + disenos.cabecera(medidas) +
            '    <Scene backgroundColor="#000000">\n        ' + "\n        ".join(partes) +
            "\n    </Scene>\n</WatchFace>\n")


def dibujar():
    piezas = {"ala_izq": ala(-1), "ala_der": ala(1), "cola": cola(), "cuerpo": cuerpo(), "cuello": cuello(),
              "cabeza": cabeza(), "ojo_abierto": ojo("abierto"), "ojo_rojo": ojo("rojo"),
              "ojo_cerrado": ojo("cerrado"), "chico": chico(), "chico_saluda": chico(brazo=True),
              "chico_dormido": chico("cerrados"), "humo1": humo(1), "humo2": humo(2), "humo3": humo(3),
              "brasa0": brasa("#FFC527"), "brasa1": brasa("#FF6A12")}
    brillo = elipse(43, 61, 7, 10).convert("L").resize((450, 450), Image.NEAREST)
    luz = Image.new("RGBA", (450, 450), (255, 180, 40, 0))
    luz.putalpha(brillo.filter(ImageFilter.GaussianBlur(9)))
    luz = bajar(luz, DY * C)
    return piezas, luz


def vista(piezas):
    img, _ = pose(piezas, 0.1, "noche")
    img.alpha_composite(bajar(piezas["chico"], DY))
    mundo = escenas.fondo_pixel("noche").resize((450, 450), Image.NEAREST)
    lienzo = Image.new("RGBA", (450, 450), (0, 0, 0, 0))
    lienzo.paste(img.resize((N * C, N * C), Image.NEAREST), (0, 0))
    return disenos.previa(lienzo, mundo, y_detras=96)


def proyecto():
    base_p = RAIZ / "caratula-claude"
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    for sub in ("res/raw", "res/xml", "res/drawable-nodpi", "res/font"):
        (DESTINO / sub).mkdir(parents=True, exist_ok=True)
    manifiesto = (base_p / "AndroidManifest.xml").read_text(encoding="utf-8")
    manifiesto = manifiesto.replace('package="mx.local.caratulaclaude"', 'package="mx.local.caratuladragonpix"')
    manifiesto = manifiesto.replace('android:label="Claude Code"', 'android:label="Dragon pixel"')
    manifiesto = manifiesto.replace('format.version" android:value="1"', 'format.version" android:value="2"')
    manifiesto = manifiesto.replace('android:minSdkVersion="33"', 'android:minSdkVersion="34"')
    (DESTINO / "AndroidManifest.xml").write_text(manifiesto, encoding="utf-8")
    for ruta in ("compilar.ps1", "res/font/jbmono.ttf"):
        shutil.copy(base_p / ruta, DESTINO / ruta)
    medidas = disenos.preparar(DESTINO)
    piezas, luz = dibujar()
    for nombre, img in piezas.items():
        guardar(nombre, img)
    guardar("brillo_pecho", luz, ampliar=False)
    for momento in escenas.MOMENTOS:
        escenas.fondo_pixel(momento).resize((450, 450), Image.NEAREST).save(RES / f"fondo_{momento}.png",
                                                                            optimize=True)
        bucle(piezas, f"viva_{momento}", momento)
    bucle(piezas, "sueno", "noche", dormido=True)
    despertar(piezas)
    llamarada(piezas)
    reacciones(piezas)
    grande(pose(piezas, 0.1, "noche", cierra=True)[0]).save(RES / "quieto.png")
    (DESTINO / "res/raw/watchface.xml").write_text(xml(medidas), encoding="utf-8")
    vista(piezas).save(RES / "preview.png")


if __name__ == "__main__":
    proyecto()
    print("listo")

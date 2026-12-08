"""Caratula Ajolote: un estanque de Xochimilco que sigue la hora, la pila y los pasos.

Genera el proyecto caratula-ajolote (ilustraciones y XML) y, con las mismas expresiones
que usa el reloj, una vista simulada en video/ para ver el diseño sin conectarlo.
"""
import math
import random
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import tocables

RAIZ = Path(__file__).parent
DESTINO = RAIZ / "caratula-ajolote"
APPS = "mx.local.esfera/mx.local.esfera.MainActivity"
K = 4  # se dibuja 4 veces mas grande para que las orillas queden suaves
random.seed(7)


# ------------------------------------------------------------------ herramientas de dibujo
def lienzo(w=450, h=450):
    return Image.new("RGBA", (w * K, h * K), (0, 0, 0, 0))


def hexa(c, a=255):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) + (a,)


def vertical(w, h, paradas):
    """Degradado vertical; paradas = [(posicion 0..1, color)]."""
    tira = Image.new("RGBA", (1, h))
    for y in range(h):
        p = y / max(1, h - 1)
        for (p0, c0), (p1, c1) in zip(paradas, paradas[1:]):
            if p0 <= p <= p1:
                f = (p - p0) / (p1 - p0 or 1)
                tira.putpixel((0, y), tuple(int(a + (b - a) * f) for a, b in zip(hexa(c0), hexa(c1))))
                break
    return tira.resize((w, h))


def bezier(p0, p1, p2, p3, n=60):
    puntos = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        puntos.append(tuple(u ** 3 * a + 3 * u * u * t * b + 3 * u * t * t * c + t ** 3 * d
                            for a, b, c, d in zip(p0, p1, p2, p3)))
    return puntos


def mascara(forma):
    m = Image.new("L", (450 * K, 450 * K), 0)
    forma(ImageDraw.Draw(m))
    return m


def caja(cx, cy, rx, ry):
    return ((cx - rx) * K, (cy - ry) * K, (cx + rx) * K, (cy + ry) * K)


def suave(img, forma_mascara, color, desenfoque, alfa=255):
    """Mancha difuminada (brillo o sombra) recortada a una forma."""
    capa = Image.new("RGBA", img.size, hexa(color, 0))
    a = forma_mascara.filter(ImageFilter.GaussianBlur(desenfoque * K)).point(lambda v: v * alfa // 255)
    capa.putalpha(a)
    return Image.alpha_composite(img, capa)


def volumen(img, m, claro, oscuro, borde=None, grosor=1.6):
    """Rellena una forma con degradado, brillo arriba y contorno fino."""
    x0, y0, x1, y1 = m.getbbox()
    deg = Image.new("RGBA", img.size, (0, 0, 0, 0))
    deg.paste(vertical(x1 - x0, y1 - y0, [(0, claro), (1, oscuro)]), (x0, y0))
    if borde:
        grande = m.filter(ImageFilter.MaxFilter(int(grosor * K) | 1))
        contorno = Image.new("RGBA", img.size, hexa(borde))
        contorno.putalpha(grande)
        img = Image.alpha_composite(img, contorno)
    deg.putalpha(m)
    return Image.alpha_composite(img, deg)


def brillo(img, m, cx, cy, rx, ry, color="#FFFFFF", alfa=130, desenfoque=7):
    mancha = ImageChops.multiply(mascara(lambda d: d.ellipse(caja(cx, cy, rx, ry), fill=255)), m)
    return suave(img, mancha, color, desenfoque, alfa)


# ------------------------------------------------------------------ el ajolote
VARIANTES = [
    ("Rosa", dict(cara=("#FFE0E7", "#F9A3BC"), piel=("#FFD6DF", "#F592B0"), borde="#C9587F",
                  branquia=("#FF8FB4", "#D63F7A"), aleta=("#FFC2D3", "#EE7FA4"), linea="#E8799F",
                  parpado="#FBB4C8", chapa="#FF5C8A", peca="#F0809F")),
    ("Dorado", dict(cara=("#FFF3C4", "#F7C455"), piel=("#FFECB0", "#EDB343"), borde="#B97F22",
                    branquia=("#FFB36B", "#E2621F"), aleta=("#FFE7A6", "#F0B54A"), linea="#E0A13A",
                    parpado="#FAD57C", chapa="#FF8A5C", peca="#E09A2C")),
    ("Azul", dict(cara=("#E3ECFF", "#9DB4F5"), piel=("#D6E2FF", "#8FA6EC"), borde="#5A6FC0",
                  branquia=("#C3A8FF", "#6E4BD6"), aleta=("#CFDBFF", "#8C9FEA"), linea="#7F93DE",
                  parpado="#B4C5F8", chapa="#C27BFF", peca="#7F93DE")),
    ("Silvestre", dict(cara=("#C2AA8C", "#87705A"), piel=("#B59C80", "#7A634F"), borde="#4A382C",
                       branquia=("#F08A9A", "#9E2F50"), aleta=("#C4AC8E", "#7C6450"), linea="#675040",
                       parpado="#A08972", chapa="#EC7A6E", peca="#F2D273")),
]
P = VARIANTES[0][1]


def rama(img, p0, p1, p2, p3, claro, oscuro):
    """Una branquia: tallo curvo con filamentos plumosos."""
    puntos = bezier(p0, p1, p2, p3, 40)
    m = mascara(lambda d: None)
    d = ImageDraw.Draw(m)
    for i, (x, y) in enumerate(puntos):
        f = i / (len(puntos) - 1)
        r = 6.5 * (1 - f) + 2.4
        d.ellipse(caja(x, y, r, r), fill=255)
        if i % 4 == 0 and 3 < i < 40:
            ax, ay = puntos[min(i + 1, 40)][0] - puntos[i - 1][0], puntos[min(i + 1, 40)][1] - puntos[i - 1][1]
            largo = math.hypot(ax, ay) or 1
            ux, uy = ax / largo, ay / largo
            pluma = 15 * math.sin(math.pi * min(1, f * 0.9 + 0.12))
            for lado in (1, -1):
                largo_p = pluma * random.uniform(0.75, 1.15)
                giro = random.uniform(0.45, 0.85)
                ex = x + (-uy * lado) * largo_p + ux * largo_p * giro
                ey = y + (ux * lado) * largo_p + uy * largo_p * giro
                curva = bezier((x, y), (x + (-uy * lado) * largo_p * 0.6, y + (ux * lado) * largo_p * 0.6),
                               (ex - ux * 2, ey - uy * 2), (ex, ey), 8)
                d.line([(a * K, b * K) for a, b in curva], fill=255, width=int(4.4 * K), joint="curve")
                d.ellipse(caja(ex, ey, 2.7, 2.7), fill=255)
    return volumen(img, m, claro, oscuro)


def branquias(lado):
    """lado -1 izquierda, 1 derecha. La cabeza tiene su centro en (225, 214)."""
    def x(dx):
        return 225 + lado * dx
    img = lienzo()
    img = rama(img, (x(50), 190), (x(66), 170), (x(80), 160), (x(100), 164), *P["branquia"])
    img = rama(img, (x(60), 208), (x(80), 198), (x(96), 196), (x(114), 205), *P["branquia"])
    img = rama(img, (x(56), 227), (x(74), 228), (x(88), 236), (x(102), 250), *P["branquia"])
    return img


def cola():
    img = lienzo()
    arriba = bezier((240, 262), (275, 246), (312, 250), (334, 224))
    abajo = bezier((334, 224), (338, 262), (300, 292), (244, 286))
    aleta = mascara(lambda d: d.polygon([(a * K, b * K) for a, b in arriba + abajo], fill=255))
    img = volumen(img, aleta, *P["aleta"], P["borde"], 1.2)
    centro = bezier((244, 272), (276, 270), (306, 262), (327, 236))
    d = ImageDraw.Draw(img)
    d.line([(a * K, b * K) for a, b in centro], fill=hexa(P["linea"]), width=3 * K, joint="curve")
    return brillo(img, aleta, 290, 258, 34, 8, alfa=110, desenfoque=5)


def cuerpo():
    img = lienzo()
    for lado in (-1, 1):  # manitas
        brazo = mascara(lambda d: None)
        d = ImageDraw.Draw(brazo)
        for x, y in bezier((225 + lado * 24, 254), (225 + lado * 40, 258), (225 + lado * 44, 266),
                           (225 + lado * 46, 274)):
            d.ellipse(caja(x, y, 7.5, 7.5), fill=255)
        for dx, dy in ((-6, 7), (1, 9), (8, 5)):
            d.line(((225 + lado * 46) * K, 274 * K, (225 + lado * (46 + dx)) * K, (274 + dy) * K), fill=255,
                   width=5 * K)
            d.ellipse(caja(225 + lado * (46 + dx), 274 + dy, 2.7, 2.7), fill=255)
        img = volumen(img, brazo, *P["piel"], P["borde"], 1.2)
    tronco = mascara(lambda d: d.ellipse(caja(225, 262, 37, 27), fill=255))
    img = volumen(img, tronco, *P["piel"], P["borde"])
    return brillo(img, tronco, 225, 272, 22, 15, P["cara"][0], 220, 5)


def cabeza():
    img = lienzo()
    def forma(d):
        d.ellipse(caja(225, 214, 70, 47), fill=255)
        d.ellipse(caja(225, 222, 62, 42), fill=255)
    m = mascara(forma)
    img = volumen(img, m, *P["cara"], P["borde"])
    img = brillo(img, m, 210, 184, 40, 16, alfa=190, desenfoque=7)
    for x in (177, 273):  # chapitas
        img = suave(img, mascara(lambda d: d.ellipse(caja(x, 231, 13, 8), fill=255)), P["chapa"], 3.5, 170)
    d = ImageDraw.Draw(img)
    for x, y, r in ((199, 182, 2.4), (212, 176, 1.8), (251, 184, 2.2), (240, 177, 1.5)):  # pecas
        d.ellipse(caja(x, y, r, r), fill=hexa(P["peca"], 170))
    return img


def trazo(img, puntos, grosor, color="#3A1D3F"):
    d = ImageDraw.Draw(img)
    d.line([(x * K, y * K) for x, y in puntos], fill=hexa(color), width=int(grosor * K), joint="curve")
    for x, y in (puntos[0], puntos[-1]):
        d.ellipse(caja(x, y, grosor / 2, grosor / 2), fill=hexa(color))


def ojos(tipo):
    img = lienzo()
    d = ImageDraw.Draw(img)
    for x in (193, 257):
        if tipo == "abiertos":
            d.ellipse(caja(x, 213, 11, 12.5), fill=hexa("#2B1438"))
            d.ellipse(caja(x, 218, 7.5, 6), fill=hexa("#5A2E6E"))
            d.ellipse(caja(x - 3.5, 208, 4.2, 4.6), fill=hexa("#FFFFFF"))
            d.ellipse(caja(x + 4, 218, 2, 2), fill=hexa("#FFFFFF", 220))
        elif tipo == "cerrados":
            trazo(img, bezier((x - 11, 212), (x - 5, 221), (x + 5, 221), (x + 11, 212)), 3.6)
        elif tipo == "felices":
            trazo(img, bezier((x - 11, 218), (x - 6, 204), (x + 6, 204), (x + 11, 218)), 4)
        else:  # cansados: medio parpado
            d.ellipse(caja(x, 216, 10, 10), fill=hexa("#2B1438"))
            d.rectangle(caja(x, 208.5, 12, 6.5), fill=hexa(P["parpado"]))
            d.ellipse(caja(x - 3, 218, 2.5, 2.5), fill=hexa("#FFFFFF"))
            trazo(img, [(x - 11, 214), (x + 11, 215)], 2.6)
    return img


def boca(tipo):
    img = lienzo()
    if tipo == "sonrisa":
        trazo(img, bezier((207, 232), (214, 243), (236, 243), (243, 232)), 3.4)
    elif tipo == "abierta":
        m = mascara(lambda d: d.chord(caja(225, 232, 15, 14), 0, 180, fill=255))
        img = volumen(img, m, "#7A2350", "#4A1038")
        img = brillo(img, m, 225, 245, 8, 5, "#FF8FAE", 255, 1)
    elif tipo == "dormido":
        d = ImageDraw.Draw(img)
        d.ellipse(caja(225, 236, 5, 4.5), fill=hexa("#6B2148"))
    else:  # triste
        trazo(img, bezier((213, 240), (219, 234), (231, 234), (237, 240)), 3)
    return img


# ------------------------------------------------------------------ el paisaje
CIELOS = {
    "amanecer": dict(cielo=[(0, "#2B2A63"), (0.55, "#B4619A"), (1, "#FFB88A")], monte="#4A2F63", nieve="#FFD9D0",
                     agua=[(0, "#4E8E9E"), (0.45, "#235A74"), (1, "#0E2A45")], astro=("#FFE0A8", 78, 128, 20)),
    "dia": dict(cielo=[(0, "#1560B8"), (0.6, "#3E95DC"), (1, "#A9DCF2")], monte="#2C5C94", nieve="#FFFFFF",
                agua=[(0, "#27AFA8"), (0.45, "#12727F"), (1, "#093A4E")], astro=("#FFF3B8", 368, 98, 19)),
    "atardecer": dict(cielo=[(0, "#35185A"), (0.5, "#B23A6E"), (1, "#FF9A4D")], monte="#3A1648", nieve="#FFB3A0",
                      agua=[(0, "#8A4E7E"), (0.4, "#3B2A63"), (1, "#141336")], astro=("#FFD166", 370, 134, 23)),
    "noche": dict(cielo=[(0, "#03051A"), (0.6, "#0B1440"), (1, "#27346F")], monte="#0B1030", nieve="#8C9BD6",
                  agua=[(0, "#17406A"), (0.45, "#0C2344"), (1, "#050C22")], astro=("#F4F1D8", 372, 100, 18)),
}
ORILLA = 166


def fondo(nombre):
    c = CIELOS[nombre]
    img = Image.new("RGBA", (450 * K, 450 * K))
    img.paste(vertical(450 * K, ORILLA * K, c["cielo"]), (0, 0))
    img.paste(vertical(450 * K, (450 - ORILLA) * K, c["agua"]), (0, ORILLA * K))
    # astro con halo
    color, x, y, r = c["astro"]
    img = suave(img, mascara(lambda d: d.ellipse(caja(x, y, r * 1.9, r * 1.9), fill=255)), color, 14, 150)
    if nombre == "noche":
        luna = ImageChops.subtract(mascara(lambda d: d.ellipse(caja(x, y, r, r), fill=255)),
                                   mascara(lambda d: d.ellipse(caja(x + 9, y - 7, r - 1, r - 1), fill=255)))
        img = volumen(img, luna, "#FFFDEB", "#E5DFB6")
        d = ImageDraw.Draw(img)
        rnd = random.Random(3)
        for _ in range(60):
            sx, sy = rnd.uniform(20, 430), rnd.uniform(14, 120)
            rr = rnd.choice((0.6, 0.8, 1.1, 1.6))
            d.ellipse(caja(sx, sy, rr, rr), fill=hexa("#FFFFFF", rnd.randint(90, 230)))
    else:
        ImageDraw.Draw(img).ellipse(caja(x, y, r, r), fill=hexa(color))
    # volcanes
    def pico(d, cx, cima, base, crater):
        lado = bezier((cx - base, ORILLA), (cx - base * 0.5, ORILLA - 8), (cx - crater - 14, cima + 16),
                      (cx - crater, cima))
        otro = bezier((cx + crater, cima), (cx + crater + 14, cima + 16), (cx + base * 0.5, ORILLA - 8),
                      (cx + base, ORILLA))
        d.polygon([(a * K, b * K) for a, b in lado + otro], fill=255)
    lejos = mascara(lambda d: pico(d, 330, 134, 105, 7))
    img = suave(img, lejos, c["monte"], 0.5, 130)
    popo = mascara(lambda d: pico(d, 112, 122, 122, 9))
    img = suave(img, popo, c["monte"], 0.3, 225)
    nieve = ImageChops.multiply(popo, mascara(lambda d: d.polygon(
        [(x * K, y * K) for x, y in ((60, 100), (170, 100), (170, 138), (136, 145), (126, 136), (115, 147),
                                     (104, 137), (92, 146), (60, 140))], fill=255)))
    img = suave(img, nieve, c["nieve"], 0.3, 220)
    # orilla del agua y su reflejo
    img = suave(img, mascara(lambda d: d.rectangle((0, (ORILLA - 1) * K, 450 * K, (ORILLA + 4) * K), fill=255)),
                "#FFFFFF", 2, 90)
    ondas = lienzo()
    d = ImageDraw.Draw(ondas)
    rnd = random.Random(11)
    for _ in range(46):
        wx, wy = rnd.uniform(20, 430), rnd.uniform(ORILLA + 4, ORILLA + 30)
        largo = rnd.uniform(8, 28)
        d.line((wx * K, wy * K, (wx + largo) * K, wy * K), fill=(255, 255, 255, rnd.randint(18, 60)), width=int(1.4 * K))
    img = Image.alpha_composite(img, ondas)
    # rayos de luz bajo el agua
    for x0, ancho, caida, a in ((70, 30, 60, 34), (160, 18, 30, 26), (280, 26, -30, 30), (372, 38, -64, 28)):
        rayo = mascara(lambda m: m.polygon([(x0 * K, ORILLA * K), ((x0 + ancho) * K, ORILLA * K),
                                            ((x0 + ancho * 2 + caida) * K, 410 * K), ((x0 + caida - 10) * K, 410 * K)],
                                           fill=255))
        img = suave(img, rayo, "#CFF6FF", 9, a if nombre != "noche" else a // 2)
    # fondo del estanque
    suelo = mascara(lambda m: m.polygon([(a * K, b * K) for a, b in
                                         bezier((0, 392), (120, 372), (200, 426), (450, 384)) + [(450, 450), (0, 450)]],
                                        fill=255))
    img = suave(img, suelo, "#050B1C", 1.5, 170)
    piedras = lienzo()
    d = ImageDraw.Draw(piedras)
    for _ in range(40):
        px, py = rnd.uniform(90, 360), rnd.uniform(404, 444)
        rr = rnd.uniform(2.5, 7)
        d.ellipse(caja(px, py, rr * 1.4, rr), fill=(140, 170, 200, rnd.randint(25, 60)))
    return Image.alpha_composite(img, piedras)


def planta(x, color, color2, alto, semilla):
    rnd = random.Random(semilla)
    img = lienzo()
    for i in range(6):
        bx = x + rnd.uniform(-22, 22)
        h = alto * rnd.uniform(0.55, 1)
        doblez = rnd.uniform(-34, 34)
        puntos = bezier((bx, 430), (bx - doblez * 0.4, 430 - h * 0.35), (bx + doblez, 430 - h * 0.65),
                        (bx + doblez * 0.5, 430 - h))
        m = mascara(lambda d: None)
        d = ImageDraw.Draw(m)
        for j, (px, py) in enumerate(puntos):
            r = 5.5 * (1 - j / len(puntos)) + 1
            d.ellipse(caja(px, py, r, r), fill=255)
            if j % 5 == 2 and j < 54:
                lado = 1 if (j // 5) % 2 else -1
                d.ellipse(caja(px + lado * 7, py - 3, 7, 3), fill=255)
        img = volumen(img, m, color, color2)
    return img


def lirio():
    """Flor sobre su hoja; centrada en (225, 225), unos 40 de ancho."""
    img = lienzo()
    hoja_ = ImageChops.subtract(mascara(lambda d: d.ellipse(caja(225, 231, 21, 7.5), fill=255)),
                                mascara(lambda d: d.polygon([(225 * K, 231 * K), (250 * K, 224 * K), (250 * K, 233 * K)],
                                                            fill=255)))
    img = volumen(img, hoja_, "#7FD98B", "#1F7A55")
    for angulo, largo, claro in ((-78, 14, "#FF9EC4"), (78, 14, "#FF9EC4"), (-44, 17, "#FFC2DA"), (44, 17, "#FFC2DA"),
                                 (0, 19, "#FFF0F7")):
        a = math.radians(angulo)
        punta = (225 + math.sin(a) * largo, 228 - math.cos(a) * largo)
        nx, ny = math.cos(a) * 7, math.sin(a) * 7
        medio = ((225 + punta[0]) / 2, (228 + punta[1]) / 2)
        forma = bezier((225, 229), (medio[0] - nx, medio[1] - ny), (medio[0] - nx * 0.6, medio[1] - ny * 0.6), punta) + \
            bezier(punta, (medio[0] + nx * 0.6, medio[1] + ny * 0.6), (medio[0] + nx, medio[1] + ny), (225, 229))
        petalo = mascara(lambda d: d.polygon([(x * K, y * K) for x, y in forma], fill=255))
        img = volumen(img, petalo, claro, "#F0679F", "#D9548B", 0.7)
    ImageDraw.Draw(img).ellipse(caja(225, 225, 4, 3), fill=hexa("#FFD447"))
    return img


def burbuja(r):
    img = lienzo()
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse(caja(225, 225, r, r), fill=(200, 240, 255, 45), outline=(230, 250, 255, 190), width=int(1.3 * K))
    img2 = lienzo()
    ImageDraw.Draw(img2).ellipse(caja(225 - r * 0.35, 225 - r * 0.38, r * 0.26, r * 0.26), fill=(255, 255, 255, 230))
    return Image.alpha_composite(img, img2)


def luz(r, color):
    img = lienzo()
    img = suave(img, mascara(lambda d: d.ellipse(caja(225, 225, r * 2.4, r * 2.4), fill=255)), color, r * 1.3, 190)
    ImageDraw.Draw(img).ellipse(caja(225, 225, r * 0.8, r * 0.8), fill=hexa("#FFFFF0"))
    return img


def camaron():
    img = lienzo()
    m = mascara(lambda d: None)
    d = ImageDraw.Draw(m)
    for i, (x, y) in enumerate(bezier((233, 221), (222, 216), (214, 224), (220, 233), 24)):
        r = 5 - i * 0.14
        d.ellipse(caja(x, y, r, r), fill=255)
    img = volumen(img, m, "#FFC48A", "#F2704D")
    trazo(img, [(232, 219), (242, 212)], 1.4, "#FFD9B0")
    ImageDraw.Draw(img).ellipse(caja(231, 220, 1.6, 1.6), fill=hexa("#33180F"))
    return img


def pildora(w, h, alfa):
    img = lienzo()
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle(caja(225, 225, w / 2, h / 2), h / 2 * K, fill=(4, 12, 32, alfa),
                        outline=(255, 255, 255, 60), width=int(1.5 * K))
    return img


def trajinera():
    """Barquita de Xochimilco; centrada en (225, 225)."""
    img = lienzo()
    casco = mascara(lambda d: d.polygon([(x * K, y * K) for x, y in
                                         ((188, 225), (262, 225), (251, 235), (199, 235))], fill=255))
    img = volumen(img, casco, "#E2574C", "#8E2B33")
    d = ImageDraw.Draw(img)
    d.line((190 * K, 227 * K, 260 * K, 227 * K), fill=hexa("#FFD447"), width=int(1.8 * K))
    for x in (205, 245):
        d.line((x * K, 225 * K, x * K, 209 * K), fill=hexa("#F4E3C1"), width=int(1.8 * K))
    for i, color in enumerate(("#F0529C", "#FFD447", "#3FC1A0", "#4C8DF6", "#FF8A3D")):
        d.pieslice(caja(225, 213, 24, 12), 180 + i * 36, 216 + i * 36, fill=hexa(color))
    d.ellipse(caja(225, 217, 4, 4), fill=hexa("#6B3A2A"))
    d.polygon([(x * K, y * K) for x, y in ((220, 225), (230, 225), (228, 219), (222, 219))], fill=hexa("#F4F1E8"))
    return img


def pez(color, claro):
    img = lienzo()
    m = mascara(lambda d: (d.ellipse(caja(228, 225, 9, 5), fill=255),
                           d.polygon([(220 * K, 225 * K), (210 * K, 219 * K), (210 * K, 231 * K)], fill=255)))
    img = volumen(img, m, claro, color)
    ImageDraw.Draw(img).ellipse(caja(232, 224, 1.4, 1.4), fill=hexa("#12203A"))
    return img


def gorro():
    img = lienzo()
    cono = mascara(lambda d: d.polygon([(a * K, b * K) for a, b in
                                        bezier((240, 176), (248, 150), (272, 138), (298, 168)) +
                                        bezier((298, 168), (284, 160), (278, 166), (282, 188))], fill=255))
    img = volumen(img, cono, "#FF6B6B", "#B81D3C", "#8A1430", 1)
    borde = mascara(lambda d: [d.ellipse(caja(238 + i * 6.4, 175 + i * 2, 6, 5.5), fill=255) for i in range(8)])
    img = volumen(img, borde, "#FFFFFF", "#DDE4F2")
    pompon = mascara(lambda d: d.ellipse(caja(299, 171, 8, 8), fill=255))
    return volumen(img, pompon, "#FFFFFF", "#D3DCEF")


def nube(w):
    img = lienzo()
    def forma(d):
        d.ellipse(caja(225, 227, w, w * 0.30), fill=255)
        d.ellipse(caja(225 - w * 0.4, 221, w * 0.42, w * 0.36), fill=255)
        d.ellipse(caja(225 + w * 0.18, 215, w * 0.50, w * 0.46), fill=255)
    return suave(img, mascara(forma), "#E9EEF8", 2.5, 205)


def velo():
    img = lienzo()
    return suave(img, mascara(lambda d: d.rectangle((0, 0, 450 * K, ORILLA * K), fill=255)), "#3D4660", 0.1, 120)


def precipitacion(nieve):
    """Patron que se repite cada 60 puntos, para animarlo sin cortes."""
    img = lienzo()
    d = ImageDraw.Draw(img)
    rnd = random.Random(21 if nieve else 22)
    puntos = [(rnd.uniform(10, 440), rnd.uniform(0, 60)) for _ in range(16 if nieve else 22)]
    for k in range(-1, 3):
        for x, y in puntos:
            yy = y + k * 60
            if not 0 <= yy <= 100:
                continue
            if nieve:
                d.ellipse(caja(x, yy, 2.4, 2.4), fill=(255, 255, 255, 220))
            else:
                d.line((x * K, yy * K, (x - 4) * K, (yy + 13) * K), fill=(200, 225, 255, 190), width=int(1.6 * K))
    return img


def salpicaduras(semilla):
    img = lienzo()
    d = ImageDraw.Draw(img)
    rnd = random.Random(semilla)
    for _ in range(11):
        x, y, r = rnd.uniform(40, 410), rnd.uniform(ORILLA + 3, ORILLA + 22), rnd.uniform(4, 9)
        d.ellipse(caja(x, y, r, r * 0.3), outline=(225, 245, 255, 170), width=int(1.2 * K))
    return img


def niebla():
    img = lienzo()
    m = mascara(lambda d: [d.ellipse(caja(x, y, 150, 17), fill=255) for x, y in ((120, 132), (330, 158), (180, 178))])
    return suave(img, m, "#E4EAF5", 11, 175)


def relampago():
    img = lienzo()
    return suave(img, mascara(lambda d: d.rectangle((0, 0, 450 * K, ORILLA * K), fill=255)), "#F2F4FF", 0.1, 150)


# ------------------------------------------------------------------ estados y capas
T = "[SECOND_MILLISECOND]"
DOS_PI = 6.2832


def onda(periodo, amplitud, fase=0.0):
    """Vaiven suave; el periodo debe dividir 60 para que no brinque al cambiar de minuto."""
    return f"{amplitud} * sin({T} * {DOS_PI / periodo:.5f} + {fase})"


H, BAT, PASOS, CARGA = "[HOUR_0_23]", "[BATTERY_PERCENT]", "[STEP_COUNT]", "[BATTERY_CHARGING_STATUS]"
DUERME = f"({H} >= 22 || {H} < 7)"
COME = f"(!{DUERME} && {CARGA})"
CANSADO = f"(!{DUERME} && !{CARGA} && {BAT} < 20)"
FELIZ = f"(!{DUERME} && !{CARGA} && {BAT} >= 20 && {PASOS} >= 6000)"
NORMAL = f"(!{DUERME} && !{CARGA} && {BAT} >= 20 && {PASOS} < 6000)"
HORARIOS = {"amanecer": f"({H} >= 6 && {H} < 9)", "dia": f"({H} >= 9 && {H} < 17)",
            "atardecer": f"({H} >= 17 && {H} < 20)", "noche": f"({H} >= 20 || {H} < 6)"}

CLIMA, HAY_CLIMA, MES = "[WEATHER.CONDITION]", "[WEATHER.IS_AVAILABLE]", "[MONTH]"


def clima(*codigos):
    return f"({HAY_CLIMA} && (" + " || ".join(f"{CLIMA} == {c}" for c in codigos) + "))"


# 2 nublado, 3 niebla, 4/6/12 lluvia, 5/7/11 nieve, 9 tormenta, 10 aguanieve, 13 neblina, 14 medio nublado
LLUEVE, NIEVA, TORMENTA = clima(4, 6, 9, 10, 12), clima(5, 7, 11), clima(9)
CERRADO = clima(2, 4, 5, 6, 7, 9, 10, 11, 12)
NUBES = clima(2, 4, 5, 6, 7, 9, 10, 11, 12, 14)
BRUMA = clima(3, 13)

IMAGENES = {}


def capa(nombre, imagen, x=0, y=0, cuando=None, dx=None, dy=None, angulo=None, pivote=None, alfa=None, centro=None, opcion=None):
    """Recorta la imagen a lo dibujado y devuelve la descripcion de la capa."""
    borde = imagen.resize((450, 450), Image.LANCZOS)
    bbox = borde.getbbox()
    recorte = borde.crop(bbox)
    IMAGENES.setdefault(nombre, recorte)
    if centro:  # colocar el centro del dibujo en este punto
        x0, y0 = centro[0] - 225 + bbox[0], centro[1] - 225 + bbox[1]
    else:
        x0, y0 = bbox[0] + x, bbox[1] + y
    ancho, alto = recorte.size
    if pivote:
        pivote = ((pivote[0] - x0) / ancho, (pivote[1] - y0) / alto)
    return dict(img=nombre, x=round(x0), y=round(y0), w=ancho, h=alto, cuando=cuando, dx=dx, dy=dy,
                angulo=angulo, pivote=pivote, alfa=alfa, opcion=opcion)


def escena():
    capas = []
    for nombre, cuando in HORARIOS.items():
        capas.append(capa("fondo_" + nombre, fondo(nombre), cuando=cuando))

    # el clima de verdad
    capas.append(capa("velo", velo(), cuando=CERRADO))
    for i, (w, y, fase) in enumerate(((44, 36, 40), (34, 112, 230), (52, 76, 400))):
        capas.append(capa(f"nube{i}", nube(w), centro=(0, y), cuando=NUBES, dx=f"(({T} * 8 + {fase}) % 480) - 20"))
    capas.append(capa("lluvia", precipitacion(False), cuando=LLUEVE, dy=f"(({T} * 120) % 60)"))
    capas.append(capa("lluvia", precipitacion(False), cuando=LLUEVE, dy=f"(({T} * 120 + 30) % 60) + 40"))
    capas.append(capa("nieve", precipitacion(True), cuando=NIEVA, dy=f"(({T} * 20) % 60)", dx=onda(4, 5)))
    capas.append(capa("nieve", precipitacion(True), cuando=NIEVA, dy=f"(({T} * 20 + 30) % 60) + 40", dx=onda(5, 5)))
    capas.append(capa("salpica_a", salpicaduras(31), cuando=f"({LLUEVE} && ({T} % 1) < 0.5)"))
    capas.append(capa("salpica_b", salpicaduras(32), cuando=f"({LLUEVE} && ({T} % 1) >= 0.5)"))
    capas.append(capa("relampago", relampago(), cuando=f"({TORMENTA} && ((({T} % 6) < 0.12) || (({T} % 6) > 0.3 && ({T} % 6) < 0.38)))"))
    capas.append(capa("niebla", niebla(), cuando=BRUMA, dx=onda(20, 18)))

    # la trajinera cruza una vez por minuto, y dos pececitos nadan al fondo
    capas.append(capa("trajinera", trajinera(), centro=(0, 160), dx=f"(({T} * 9 + 250) % 540) - 45",
                      dy=onda(3, 1.2)))
    capas.append(capa("pez_a", pez("#F29B3F", "#FFD58A"), centro=(0, 262), dx=f"(({T} * 18) % 540) - 45",
                      dy=onda(3, 6)))
    capas.append(capa("pez_b", pez("#3FA7C9", "#A8ECFF").transpose(Image.FLIP_LEFT_RIGHT), centro=(450, 352),
                      dx=f"45 - (({T} * 9 + 300) % 540)", dy=onda(4, 5, 2)))

    capas.append(capa("planta_izq", planta(60, "#5FD6A0", "#14604F", 118, 5), angulo=onda(6, 4), pivote=(60, 430)))
    capas.append(capa("planta_der", planta(394, "#47C2B5", "#10465A", 112, 9), angulo=onda(5, 5, 1.6),
                      pivote=(394, 430)))

    # lirios: florece uno por cada mil pasos
    flor = lirio()
    for i, (x, y) in enumerate(((52, 182), (398, 184), (88, 171), (362, 170), (66, 205), (386, 208))):
        capas.append(capa("lirio", flor, centro=(x, y), cuando=f"({PASOS} >= {(i + 1) * 1000})",
                          dy=onda(4, 2, i), angulo=onda(6, 5, i * 2), pivote=(x, y)))

    # burbujas y luciernagas
    for i, (x, r, rapidez, fase) in enumerate(((112, 5, 18, 0), (336, 4, 12, 55), (352, 6.5, 15, 130),
                                               (98, 3.5, 24, 90))):
        sube = f"0 - (({T} * {rapidez} + {fase}) % 180)"
        capas.append(capa(f"burbuja{i}", burbuja(r), centro=(x, 372), dy=sube,
                          dx=onda(3, 4, i), alfa=f"255 - (({T} * {rapidez} + {fase}) % 180)"))
    brillo_ = luz(3.2, "#E8FF8A")
    for i, (x, y) in enumerate(((70, 92), (336, 60), (128, 150), (388, 146))):
        capas.append(capa("luciernaga", brillo_, centro=(x, y), cuando=f'({HORARIOS["noche"]} && !{LLUEVE})', dx=onda(10, 14, i * 1.7),
                          dy=onda(6, 9, i), alfa=f"150 + {onda(2 + i % 2, 105, i)}"))

    # el ajolote: todas sus piezas flotan juntas
    flota = onda(4, 5)
    global P
    for v, (_, colores) in enumerate(VARIANTES):
        P = colores
        random.seed(7)  # las branquias salen iguales en todos los colores
        capas += [
            capa(f"cola_{v}", cola(), angulo=onda(3, 7), pivote=(248, 272), dy=flota, opcion=v),
            capa(f"branquias_izq_{v}", branquias(-1), angulo=onda(3, 6), pivote=(172, 212), dy=flota, opcion=v),
            capa(f"branquias_der_{v}", branquias(1), angulo=onda(3, -6), pivote=(278, 212), dy=flota, opcion=v),
            capa(f"cuerpo_{v}", cuerpo(), dy=flota, opcion=v),
            capa(f"cabeza_{v}", cabeza(), dy=flota, opcion=v),
            capa(f"ojos_cansados_{v}", ojos("cansados"), cuando=CANSADO, dy=flota, opcion=v),
        ]
    P = VARIANTES[0][1]
    parpadeo = f"(({T} % 5) < 0.2)"
    abiertos, cerrados, felices = (ojos(t) for t in ("abiertos", "cerrados", "felices"))
    sonrisa, abierta, dormida, triste = (boca(t) for t in ("sonrisa", "abierta", "dormido", "triste"))
    partes = [
        capa("ojos_abiertos", abiertos, cuando=f"({NORMAL} && !{parpadeo})", dy=flota),
        capa("ojos_cerrados", cerrados, cuando=f"({DUERME} || ({NORMAL} && {parpadeo}))", dy=flota),
        capa("ojos_felices", felices, cuando=f"({COME} || {FELIZ})", dy=flota),
        capa("boca_sonrisa", sonrisa, cuando=NORMAL, dy=flota),
        capa("boca_abierta", abierta, cuando=f"({FELIZ} || ({COME} && ({T} % 1) < 0.5))", dy=flota),
        capa("boca_dormida", dormida, cuando=DUERME, dy=flota),
        capa("boca_sonrisa", sonrisa, cuando=f"({COME} && ({T} % 1) >= 0.5)", dy=flota),
        capa("boca_triste", triste, cuando=CANSADO, dy=flota),
    ]
    capas += partes
    capas.append(capa("gorro", gorro(), cuando=f"({MES} == 12)", dy=flota))

    # comida cuando carga
    shrimp = camaron()
    for i, (x0, y0) in enumerate(((330, 190), (352, 244), (318, 292))):
        avance = f"(({T} * 0.5 + {i * 0.33:.2f}) % 1)"
        capas.append(capa("camaron", shrimp, centro=(x0, y0), cuando=COME, dx=f"{avance} * {225 - x0}",
                          dy=f"{avance} * {238 - y0}", alfa=f"255 * (1 - {avance} * {avance})"))
    # suenos cuando duerme
    for i, r in enumerate((3.5, 5.5, 8)):
        avance = f"(({T} * 0.25 + {i * 0.33:.2f}) % 1)"
        capas.append(capa(f"sueno{i}", burbuja(r), centro=(284, 190), cuando=DUERME, dx=f"{avance} * 34",
                          dy=f"0 - {avance} * 40", alfa=f"255 * (1 - {avance})"))

    capas.append(capa("base_datos", pildora(330, 36, 105), centro=(225, 303)))
    capas.append(capa("base_apps", pildora(132, 52, 130), centro=(225, 367)))
    return capas


# ------------------------------------------------------------------ XML para el reloj
def escapar(v):
    return v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cambio(destino, valor):
    return f'<Transform target="{destino}" value="{escapar(valor)}" />'


OCULTO = '<Variant mode="AMBIENT" target="alpha" value="0" />'


def xml_capa(i, c):
    cambios = ""
    if c["dx"]:
        cambios += cambio("x", f'{c["x"]} + ({c["dx"]})')
    if c["dy"]:
        cambios += cambio("y", f'{c["y"]} + ({c["dy"]})')
    if c["angulo"]:
        cambios += cambio("angle", c["angulo"])
    if c["cuando"] and c["alfa"]:
        cambios += cambio("alpha", f'{c["cuando"]} ? ({c["alfa"]}) : 0')
    elif c["cuando"]:
        cambios += cambio("alpha", f'{c["cuando"]} ? 255 : 0')
    elif c["alfa"]:
        cambios += cambio("alpha", c["alfa"])
    pivote = f' pivotX="{c["pivote"][0]:.3f}" pivotY="{c["pivote"][1]:.3f}"' if c["pivote"] else ""
    return (f'<Group x="{c["x"]}" y="{c["y"]}" width="{c["w"]}" height="{c["h"]}" name="c{i}"{pivote}>{cambios}'
            f'<PartImage x="0" y="0" width="{c["w"]}" height="{c["h"]}"><Image resource="{c["img"]}" /></PartImage>'
            f'</Group>')


def xml_dibujos(capas):
    """Las capas de cada color van agrupadas en la opcion que elige el usuario."""
    partes, i = [], 0
    while i < len(capas):
        if capas[i]["opcion"] is None:
            partes.append(xml_capa(i, capas[i]))
            i += 1
            continue
        opciones = ""
        j = i
        while j < len(capas) and capas[j]["opcion"] is not None:
            j += 1
        for v in range(len(VARIANTES)):
            opciones += f'<ListOption id="{v}">' + "".join(
                xml_capa(n, capas[n]) for n in range(i, j) if capas[n]["opcion"] == v) + "</ListOption>"
        partes.append(f'<ListConfiguration id="color">{opciones}</ListConfiguration>')
        i = j
    return "\n            ".join(partes)


CHAT = "mx.local.herramientas/mx.local.herramientas.ChatActivity"
TIEMPO = "com.samsung.android.watch.weather/com.samsung.android.watch.weather.ui.WeatherActivity"


def xml(capas):
    opciones = "".join(f'<ListOption id="{v}" displayName="color_{v}" />' for v in range(len(VARIANTES)))
    fecha = ('<Template>%s %s %s<Parameter expression="[DAY_OF_WEEK_S]" /><Parameter expression="[DAY]" />'
             '<Parameter expression="[MONTH_S]" /></Template>')

    def texto_arriba(x, contenido, color):
        return (f'<PartText x="{x}" y="4" width="124" height="32"><Text align="CENTER">'
                f'<Font family="SYNC_TO_DEVICE" size="23" color="{color}">{contenido}</Font></Text></PartText>')

    datos = ""
    for nombre, x, formato, expresion, color in (("bateria", 62, "%d%%", "BATTERY_PERCENT", "#B8FFE0"),
                                                 ("pulso", 171, "♥ %d", "HEART_RATE", "#FFC2D1"),
                                                 ("pasos", 280, "👣 %d", "STEP_COUNT", "#FFE59A")):
        contenido = f'<Template>{formato}<Parameter expression="[{expresion}]" /></Template>'
        datos += (f'\n        <PartText x="{x}" y="288" width="108" height="34" name="{nombre}">{OCULTO}'
                  f'<Text align="CENTER"><Font family="SYNC_TO_DEVICE" size="25" color="{color}">{contenido}'
                  f'</Font></Text></PartText>')

    # la fecha y la temperatura van a los lados: en medio Samsung pone el icono de carga
    temperatura = '<Template>%d°<Parameter expression="[WEATHER.TEMPERATURE]" /></Template>'
    return f'''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="450" height="450">
    <Metadata key="CLOCK_TYPE" value="DIGITAL" />
    <Metadata key="PREVIEW_TIME" value="10:10:00" />
    <UserConfigurations>
        <ListConfiguration id="color" displayName="color_titulo" defaultValue="0">{opciones}</ListConfiguration>
    </UserConfigurations>
    <Scene backgroundColor="#000000">
        <Group x="0" y="0" width="450" height="450" name="estanque">
            {OCULTO}
            {xml_dibujos(capas)}
        </Group>
        <Group x="78" y="28" width="124" height="40" name="tocaFecha">
            <Launch target="CALENDAR" />
            {texto_arriba(0, fecha, "#E8EEFF")}
        </Group>
        <Group x="248" y="28" width="124" height="40" name="tocaClima">
            <Launch target="{TIEMPO}" />
            {OCULTO}
            <Group x="0" y="0" width="124" height="40" name="temperatura">
                {cambio("alpha", f"{HAY_CLIMA} ? 255 : 0")}
                {texto_arriba(0, temperatura, "#FFE59A")}
            </Group>
        </Group>
        <Group x="96" y="64" width="258" height="88" name="tocaHora">
            <Launch target="ALARM" />
            <DigitalClock x="0" y="0" width="258" height="88">
                <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="0" width="258" height="88">
                    <Font family="SYNC_TO_DEVICE" size="82" color="#FFFFFF" />
                </TimeText>
            </DigitalClock>
        </Group>
        <Group x="162" y="172" width="126" height="102" name="tocaAjolote">
            <Launch target="{CHAT}" />
            {OCULTO}
        </Group>{datos}
        <Group x="159" y="341" width="132" height="70" name="botonApps">
            <Launch target="{APPS}" />
            {OCULTO}
            <PartText x="0" y="8" width="132" height="38">
                <Text align="CENTER"><Font family="SYNC_TO_DEVICE" size="28" color="#FFFFFF">apps</Font></Text>
            </PartText>
        </Group>
    </Scene>
</WatchFace>
'''


# ------------------------------------------------------------------ vista simulada
def valor(expresion, datos):
    py = expresion.replace("&&", " and ").replace("||", " or ")
    py = py.replace("!=", "<>").replace("!", " not ").replace("<>", "!=")
    for clave, v in datos.items():
        py = py.replace(clave, repr(v))
    return eval(py, {"sin": math.sin})


def cuadro(capas, hora, minuto, t, bateria, pasos, carga=False, tiempo=8, color=0, temp=21, mes=12):
    datos = {T: t, H: hora, BAT: bateria, PASOS: pasos, CARGA: carga, CLIMA: tiempo, HAY_CLIMA: True, MES: mes}
    img = Image.new("RGBA", (450, 450), (0, 0, 0, 255))
    for c in capas:
        if c["opcion"] not in (None, color):
            continue
        if c["cuando"] and not valor(c["cuando"], datos):
            continue
        parte = IMAGENES[c["img"]]
        x = c["x"] + (valor(c["dx"], datos) if c["dx"] else 0)
        y = c["y"] + (valor(c["dy"], datos) if c["dy"] else 0)
        hoja_ = Image.new("RGBA", (450, 450), (0, 0, 0, 0))
        hoja_.paste(parte, (c["x"], c["y"]), parte)
        if c["angulo"]:
            centro = (c["x"] + c["pivote"][0] * c["w"], c["y"] + c["pivote"][1] * c["h"])
            hoja_ = hoja_.rotate(-valor(c["angulo"], datos), resample=Image.BICUBIC, center=centro)
        hoja_ = hoja_.transform((450, 450), Image.AFFINE, (1, 0, c["x"] - x, 0, 1, c["y"] - y), resample=Image.BILINEAR)
        if c["alfa"]:
            f = max(0, min(255, valor(c["alfa"], datos))) / 255
            hoja_.putalpha(hoja_.getchannel("A").point(lambda v: int(v * f)))
        img = Image.alpha_composite(img, hoja_)
    d = ImageDraw.Draw(img)
    segoe = lambda s: ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", s)
    d.text((140, 48), "mar 8 dic", font=segoe(23), fill="#E8EEFF", anchor="mm")
    d.text((310, 48), f"{temp}°", font=segoe(23), fill="#FFE59A", anchor="mm")
    d.text((225, 105), f"{hora:02d}:{minuto:02d}", font=segoe(88), fill="#FFFFFF", anchor="mm")
    d.text((116, 304), f"{bateria}%", font=segoe(24), fill="#FF5252" if bateria < 20 else "#B8FFE0", anchor="mm")
    d.text((225, 304), "♥ 72", font=segoe(24), fill="#FFC2D1", anchor="mm")
    emoji = ImageFont.truetype(r"C:\Windows\Fonts\seguiemj.ttf", 21)
    d.text((310, 305), "👣", font=emoji, embedded_color=True, anchor="mm")
    d.text((325, 304), str(pasos), font=segoe(24), fill="#FFE59A", anchor="lm")
    d.text((225, 366), "apps", font=segoe(28), fill="#FFFFFF", anchor="mm")
    return img.convert("RGB")


def redondo(img, lado, fondo_color):
    m = Image.new("L", (lado * 3, lado * 3), 0)
    ImageDraw.Draw(m).ellipse((0, 0, lado * 3 - 1, lado * 3 - 1), fill=255)
    base = Image.new("RGB", (lado, lado), fondo_color)
    base.paste(img.resize((lado, lado), Image.LANCZOS), (0, 0), m.resize((lado, lado), Image.LANCZOS))
    return base


CASOS = [("Rosa, de día", dict(hora=12, minuto=10, bateria=74, pasos=3400, tiempo=8)),
         ("Dorado: llueve", dict(hora=16, minuto=5, bateria=66, pasos=2600, tiempo=6, color=1, temp=17)),
         ("Azul: atardecer y meta", dict(hora=18, minuto=35, bateria=52, pasos=6240, tiempo=14, color=2, temp=19)),
         ("Silvestre: cargando", dict(hora=8, minuto=20, bateria=41, pasos=900, carga=True, tiempo=3, color=3, temp=11)),
         ("Noche: duerme", dict(hora=23, minuto=15, bateria=47, pasos=4100, tiempo=1, temp=12)),
         ("Tormenta y poca pila", dict(hora=17, minuto=50, bateria=12, pasos=4600, tiempo=9, temp=15))]


def hoja_estados(capas, ruta):
    salida = Image.new("RGB", (1470, 1030), (18, 18, 22))
    d = ImageDraw.Draw(salida)
    titulo = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 30)
    for i, (nombre, caso) in enumerate(CASOS):
        x, y = 30 + (i % 3) * 480, 20 + (i // 3) * 510
        salida.paste(redondo(cuadro(capas, t=1.0, **caso), 450, (18, 18, 22)), (x, y))
        d.text((x + 225, y + 478), nombre, font=titulo, fill=(235, 235, 240), anchor="mm")
    salida.save(ruta)


def video(capas, ruta):
    """Cada caso cuatro segundos, a 24 cuadros."""
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "600x600",
                           "-r", "24", "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", str(ruta)],
                          stdin=subprocess.PIPE)
    n = 0
    for nombre, caso in CASOS:
        for _ in range(96):
            ff.stdin.write(redondo(cuadro(capas, t=(n / 24) % 60, **caso), 600, (0, 0, 0)).tobytes())
            n += 1
    ff.stdin.close()
    assert ff.wait() == 0


def proyecto(capas):
    base = RAIZ / "caratula-claude"
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    for sub in ("res/raw", "res/xml", "res/drawable-nodpi"):
        (DESTINO / sub).mkdir(parents=True, exist_ok=True)
    manifiesto = (base / "AndroidManifest.xml").read_text(encoding="utf-8")
    manifiesto = manifiesto.replace('package="mx.local.caratulaclaude"', 'package="mx.local.caratulaajolote"')
    manifiesto = manifiesto.replace('android:label="Claude Code"', 'android:label="Ajolote"')
    manifiesto = manifiesto.replace('android:name="com.google.wear.watchface.format.version" android:value="1"',
                                    'android:name="com.google.wear.watchface.format.version" android:value="2"')
    manifiesto = manifiesto.replace('android:minSdkVersion="33"', 'android:minSdkVersion="34"')
    (DESTINO / "AndroidManifest.xml").write_text(manifiesto, encoding="utf-8")
    for ruta in ("compilar.ps1", "res/xml/watch_face_info.xml"):
        shutil.copy(base / ruta, DESTINO / ruta)
    info = (DESTINO / "res/xml/watch_face_info.xml").read_text(encoding="utf-8")
    (DESTINO / "res/xml/watch_face_info.xml").write_text(
        info.replace('<Editable value="false" />', '<Editable value="true" />'), encoding="utf-8")
    (DESTINO / "res/values").mkdir(exist_ok=True)
    nombres = "".join(f'\n    <string name="color_{v}">{n}</string>' for v, (n, _) in enumerate(VARIANTES))
    (DESTINO / "res/values/strings.xml").write_text(
        f'<resources>\n    <string name="color_titulo">Tu ajolote</string>{nombres}\n</resources>\n', encoding="utf-8")
    for nombre, imagen in IMAGENES.items():
        imagen.save(DESTINO / "res/drawable-nodpi" / f"{nombre}.png", optimize=True)
    (DESTINO / "res/raw/watchface.xml").write_text(xml(capas), encoding="utf-8")
    tocables.ZONA["caratula-ajolote"] = (280, 48)
    tocables.aplicar(["caratula-ajolote"])
    redondo(cuadro(capas, t=1.0, **CASOS[1][1]), 450, (0, 0, 0)).save(DESTINO / "res/drawable-nodpi/preview.png")


if __name__ == "__main__":
    capas = escena()
    proyecto(capas)
    (RAIZ / "video").mkdir(exist_ok=True)
    hoja_estados(capas, RAIZ / "video" / "ajolote-estados.png")
    video(capas, RAIZ / "video" / "ajolote-vista.mp4")
    print("listo", len(capas), "capas,", len(IMAGENES), "imagenes")

"""Mundos detras de los dragones (noche, dia y ocaso), ruido y fuego."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

MOMENTOS = ("noche", "dia", "ocaso")
# cielo medio, cielo en el horizonte, astro, halo, luz de canto, montaña lejana
TONOS = {
    "noche": ((8, 14, 38), (22, 36, 78), (176, 200, 236), (60, 110, 220), (110, 170, 255), (14, 22, 46)),
    "dia": ((34, 12, 6), (124, 50, 10), (255, 170, 60), (230, 90, 10), (255, 176, 80), (52, 20, 10)),
    "ocaso": ((26, 4, 18), (96, 10, 26), (214, 52, 40), (170, 10, 20), (255, 70, 60), (38, 6, 18)),
}


def ruido(semilla, alto, ancho, celda, octavas=4):
    """Ruido suave de varias capas, entre 0 y 1."""
    azar = np.random.default_rng(semilla)
    total, peso, suma = np.zeros((alto, ancho)), 1.0, 0.0
    for o in range(octavas):
        c = max(1, celda >> o)
        chico = (azar.random((alto // c + 3, ancho // c + 3)) * 255).astype(np.uint8)
        grande = Image.fromarray(chico).resize((chico.shape[1] * c, chico.shape[0] * c), Image.BICUBIC)
        total += np.array(grande, float)[:alto, :ancho] / 255 * peso
        suma += peso
        peso *= 0.55
    return total / suma


def mezclar(a, b, t):
    return a + (np.array(b, float) - a) * np.clip(t, 0, 1)[..., None]


def cordillera(semilla, ancho, base, altura, picos):
    azar = random.Random(semilla)
    xs = np.linspace(0, ancho - 1, picos)
    ys = [base - azar.uniform(0.15, 1.0) * altura if i % 2 else base for i in range(picos)]
    linea = np.interp(np.arange(ancho), xs, ys)
    return linea + (ruido(semilla + 1, 1, ancho, 8)[0] - 0.5) * altura * 0.5


# estrellas que titilan: se dibujan en la animacion, detras del dragon
TITILAN = [(34, 138), (62, 196), (96, 126), (128, 172), (30, 262), (78, 300), (152, 118), (352, 124), (398, 168),
           (424, 236), (368, 262), (412, 318), (346, 330), (52, 232), (118, 228), (390, 108)]
VIA = {"noche": ((70, 96, 190), (176, 150, 214)), "dia": ((150, 70, 22), (236, 168, 96)),
       "ocaso": ((130, 24, 66), (226, 96, 120))}


def fondo(momento):
    """Fondo realista de 450: cielo lleno de estrellas con la via lactea, montañas y niebla."""
    medio, horizonte, _, halo, _, lejos = TONOS[momento]
    orilla, nucleo = VIA[momento]
    y, x = np.mgrid[0:450, 0:450].astype(float)
    img = np.zeros((450, 450, 3))
    img = mezclar(img, medio, (y - 30) / 190)
    img = mezclar(img, horizonte, (y - 220) / 180)

    # via lactea en diagonal, con nubes de polvo oscuro
    ang = math.radians(-38)
    d = (x - 240) * math.sin(-ang) + (y - 200) * math.cos(ang) + (ruido(13, 450, 450, 72) - 0.5) * 70
    banda = np.exp(-(d / 62) ** 2)
    grumo = ruido(14, 450, 450, 40, 5)
    img = mezclar(img, orilla, banda * np.clip(grumo * 1.5 - 0.25, 0, 1) * 0.85)
    img = mezclar(img, nucleo, np.exp(-(d / 26) ** 2) * np.clip(grumo * 2.2 - 0.75, 0, 1) * 0.8)
    img = mezclar(img, (2, 2, 8), np.exp(-(d / 22) ** 2) * np.clip(ruido(15, 450, 450, 24) * 3 - 1.45, 0, 1) * 0.75)

    azar = random.Random(5)
    for i in range(1500):
        sx, sy = azar.randrange(450), azar.randrange(450)
        if i > 800 and abs(d[sy, sx]) > 50:  # mas apretadas dentro de la via
            continue
        brillo = 45 + 210 * azar.random() ** 3
        tinte = azar.choice(((1, 1, 1), (0.75, 0.85, 1), (1, 0.9, 0.75)))
        img[sy, sx] = np.maximum(img[sy, sx], np.array(tinte) * brillo)

    capa = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).convert("RGBA")
    for _ in range(34):
        estrella(capa, azar.randrange(20, 430), azar.randrange(40, 330), azar.uniform(0.35, 0.9))
    for sx, sy in ((70, 150), (386, 196), (112, 92), (342, 86)):
        estrella(capa, sx, sy, 1.25)
    img = np.array(capa.convert("RGB"), float)

    for semilla, base, altura, picos, color in ((31, 372, 74, 13, lejos), (41, 418, 62, 9, (3, 3, 6))):
        cresta = cordillera(semilla, 450, base, altura, picos)
        dentro = np.clip(y - cresta[None, :], 0, 1)[..., None]
        img = img * (1 - dentro) + np.array(color, float) * dentro
    niebla = np.exp(-((y - 392) / 22) ** 2) * ruido(51, 450, 450, 48)
    img = mezclar(img, halo, niebla * 0.34)

    borde = np.clip((np.hypot(x - 225, y - 225) - 185) / 55, 0, 1)
    img *= (1 - 0.45 * borde)[..., None]
    img *= np.clip(y / 90, 0.35, 1)[..., None]  # arriba mas oscuro: ahi va la hora
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def estrella(img, x, y, fuerza):
    """Estrella con halo y destello en cruz."""
    lado = 25
    c = lado // 2
    yy, xx = np.mgrid[0:lado, 0:lado].astype(float) - c
    punto = np.exp(-(xx ** 2 + yy ** 2) / 2.2)
    cruz = (np.exp(-np.abs(yy) * 2.4) * np.exp(-np.abs(xx) / 3.4) +
            np.exp(-np.abs(xx) * 2.4) * np.exp(-np.abs(yy) / 3.4))
    alfa = np.clip((punto + 0.7 * cruz * min(1.0, fuerza)) * fuerza, 0, 1)
    capa = np.zeros((lado, lado, 4), np.uint8)
    capa[..., :3] = (226, 236, 255)
    capa[..., 3] = (alfa * 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(capa, "RGBA"), (int(x) - c, int(y) - c))


BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 - 0.5


def fondo_pixel(momento, lado=90):
    """El mismo mundo en cuadritos, con castillo y rio de lava."""
    medio, horizonte, astro, halo, _, lejos = TONOS[momento]
    y, x = np.mgrid[0:lado, 0:lado].astype(float)
    trama = np.tile(BAYER, (lado // 4 + 1, lado // 4 + 1))[:lado, :lado]

    def escalones(t, colores):
        n = len(colores) - 1
        i = np.clip(np.floor(t * n + trama + 0.5), 0, n).astype(int)
        return np.array(colores, float)[i]

    t = np.clip((y - 8) / 58, 0, 1)
    img = escalones(t, [(0, 0, 0), tuple(v // 2 for v in medio), medio,
                        tuple((a + b) // 2 for a, b in zip(medio, horizonte)), horizonte])
    cx, cy, r = 62, 40, 21
    d = np.hypot(x - cx, y - cy)
    aureola = (d > r) & (d < r + 7) & (trama + 0.5 < (r + 7 - d) / 9)
    img[aureola] = halo
    disco = d <= r
    img[disco] = np.array(astro) * 0.82
    img[disco & (np.hypot(x - cx + 6, y - cy + 6) > r)] = np.array(astro) * 0.55
    for ex, ey, er in ((55, 33, 4), (68, 44, 5), (60, 52, 3), (70, 30, 2), (50, 45, 2)):
        img[np.hypot(x - ex, y - ey) <= er] = np.array(astro) * 0.6
    if momento == "noche":
        azar = random.Random(9)
        for _ in range(44):
            sx, sy = azar.randrange(lado), azar.randrange(6, 44)
            if math.hypot(sx - cx, sy - cy) > r + 8:
                img[sy, sx] = azar.choice(((255, 255, 255), (120, 150, 220), (190, 210, 255)))

    for semilla, base, altura, picos, color in ((61, 72, 20, 11, lejos), (71, 82, 12, 9, (6, 4, 8))):
        cresta = cordillera(semilla, lado, base, altura, picos)
        img[y > cresta[None, :]] = color

    def bloque(x0, y0, w, h, color=(6, 4, 8)):
        img[y0:y0 + h, x0:x0 + w] = color

    for tx, ty, w, h in ((5, 52, 4, 26), (11, 58, 8, 20), (20, 47, 3, 31), (14, 54, 3, 6)):  # castillo
        bloque(tx, ty, w, h)
        for i in range(0, w, 2):
            bloque(tx + i, ty - 1, 1, 1)
        bloque(tx + w // 2, ty - 4, 1, 3)
    for vx, vy in ((6, 57), (21, 52), (13, 63), (16, 63), (21, 60)):
        bloque(vx, vy, 1, 2, (255, 190, 70))

    centro = 85 + np.sin(x * 0.17) * 1.6
    rio = np.abs(y - centro) < 2.4 + np.sin(x * 0.31) * 0.8
    veta = ruido(81, lado, lado, 6, 2)
    img[rio] = (150, 28, 6)
    img[rio & (veta > 0.48)] = (234, 84, 10)
    img[rio & (veta > 0.62)] = (255, 190, 50)
    img[(np.abs(y - centro) < 5) & ~rio & (y > 79) & (trama > 0.15)] = (60, 10, 6)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


RAMPA = np.array([(0, 0, 0, 0), (90, 6, 2, 170), (200, 34, 4, 235), (255, 108, 8, 255), (255, 186, 40, 255),
                  (255, 240, 160, 255), (255, 255, 235, 255)], float)


def colorear_fuego(calor, azul=False):
    """Convierte calor (0..1) en color de fuego con transparencia."""
    pos = (0.0, 0.16, 0.32, 0.5, 0.68, 0.86, 1.0)
    capa = np.stack([np.interp(calor, pos, RAMPA[:, i]) for i in range(4)], axis=-1)
    if azul:
        capa[..., [0, 2]] = capa[..., [2, 0]]
    return Image.fromarray(capa.astype(np.uint8), "RGBA")


class Estallido:
    """Fuego que sale de la boca, se abre hacia ti y llena la pantalla."""

    def __init__(self, lado, boca, semilla=3):
        self.lado, self.boca = lado, boca
        self.y, self.x = np.mgrid[0:lado, 0:lado].astype(float)
        c = max(4, lado // 9)
        a = ruido(semilla, lado * 3, lado, c)
        b = ruido(semilla + 1, lado * 3, lado, max(2, c // 3), 3)
        self.a, self.b = np.vstack([a, a[::-1]]), np.vstack([b, b[::-1]])  # ida y vuelta: sin cortes
        self.alto = lado * 6

    def calor(self, n, radio, fuerza):
        k = self.lado / 450
        dx, dy = self.x - self.boca[0], self.y - self.boca[1]
        corre = int(n * 38 * k)
        yy = (self.y.astype(int) + corre) % self.alto
        yy2 = (self.y.astype(int) + int(corre * 1.9)) % self.alto
        turbio = self.a[yy, self.x.astype(int)] * 0.6 + self.b[yy2, self.x.astype(int)] * 0.4
        distancia = np.hypot(dx * 0.92, dy * np.where(dy < 0, 0.72, 1.1))  # sube mas de lo que baja
        distancia = distancia + (turbio - 0.5) * radio * 1.5
        base = np.clip(1.12 - distancia / max(radio, 1), 0, 1)
        return np.clip(base * (0.35 + 1.3 * turbio) * fuerza, 0, 0.84)

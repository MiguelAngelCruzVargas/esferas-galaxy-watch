"""Caratula Dragon guardian.

Usa las imagenes de la carpeta dragon (dragon.jpg, dormido.jpg, fuego1.jpg, fuego2.jpg) y genera
el proyecto caratula-dragon. Mientras la pantalla esta encendida
corre en bucle un respiro (humo, brasas, lava); al tocar al dragon escupe fuego.
"""
import math
import random
import shutil
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

import disenos
import escenas
from tocables import DESTINO as TOCAR

RAIZ = Path(__file__).parent
FOTOS = RAIZ / "dragon"
DESTINO = RAIZ / "caratula-dragon"
RES = DESTINO / "res/drawable-nodpi"
APPS = "mx.local.esfera/mx.local.esfera.MainActivity"
CHAT = "mx.local.herramientas/mx.local.herramientas.ChatActivity"
LADO = 450
CORAL = (217, 119, 87)
MASCOTA_X, MASCOTA_Y = 88, 294  # sentado sobre el hombro


def foto(nombre):
    img = Image.open(FOTOS / f"{nombre}.jpg").convert("RGB").resize((LADO, LADO), Image.LANCZOS)
    a = np.array(img)
    a[a.max(axis=2) < 12] = 0  # negro puro: en la pantalla OLED esos puntos no gastan
    return Image.fromarray(a)


def suave(caja, borde, tam=(LADO, LADO)):
    m = Image.new("L", tam, 0)
    ImageDraw.Draw(m).rectangle(caja, fill=255)
    return m.filter(ImageFilter.GaussianBlur(borde))


def capa_color(mascara, color):
    img = Image.new("RGBA", mascara.size, color + (0,))
    img.putalpha(mascara)
    return img


# ------------------------------------------------------------------ el muñequito de Claude Code
def mascota(ojos="abiertos", brazo=False, escala=0.46):
    img = Image.new("RGBA", (120 * 4, 90 * 4), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def r(x, y, w, h, color=CORAL):
        d.rectangle((x * 4, y * 4, (x + w) * 4 - 1, (y + h) * 4 - 1), fill=color)

    r(20, 8, 80, 54)
    r(4, 30, 16, 16)
    r(100, 14 if brazo else 30, 16, 16)
    for x in (26, 42, 70, 86):
        r(x, 62, 8, 18)
    for x in (36, 76):
        if ojos == "abiertos":
            r(x, 20, 8, 16, (20, 20, 19))
        else:
            r(x - 3, 29, 14, 4, (20, 20, 19))
    return img.resize((round(120 * escala), round(90 * escala)), Image.LANCZOS)


def malvavisco(img, tostado):
    """El muñequito acerca un malvavisco a la llama."""
    d = ImageDraw.Draw(img)
    mano = (MASCOTA_X + 50, MASCOTA_Y + 17)
    punta = (MASCOTA_X + 76, MASCOTA_Y - 18)
    d.line([mano, punta], fill=(196, 150, 104), width=3)
    color = tuple(int(a + (b - a) * tostado) for a, b in zip((255, 250, 240), (196, 118, 52)))
    d.rounded_rectangle((punta[0] - 7, punta[1] - 8, punta[0] + 9, punta[1] + 5), 4, fill=color,
                        outline=(120, 80, 50) if tostado > 0.5 else (214, 205, 190))


# ------------------------------------------------------------------ imagenes derivadas
def derivadas():
    base, dormido, fuego1, fuego2 = foto("dragon"), foto("dormido"), foto("fuego1"), foto("fuego2")

    # donde estan los ojos: lo unico que cambia entre la imagen despierta y la dormida
    cambio = np.abs(np.array(base, int) - np.array(dormido, int)).sum(axis=2)
    zona = np.zeros_like(cambio, bool)
    zona[185:240, 170:300] = True
    ys, xs = np.nonzero((cambio > 90) & zona)
    ojo = (int(np.percentile(xs, 4)) - 8, int(np.percentile(ys, 4)) - 7,
           int(np.percentile(xs, 96)) + 8, int(np.percentile(ys, 96)) + 7)

    parpado = dormido.convert("RGBA")
    parpado.putalpha(suave(ojo, 3))

    # grietas de lava e iris: los pixeles naranjas
    a = np.array(base, int)
    naranja = (a[..., 0] > 95) & (a[..., 0] > a[..., 1] * 1.7) & (a[..., 2] < 80)
    iris = np.zeros_like(naranja)
    iris[ojo[1]:ojo[3], ojo[0]:ojo[2]] = True
    iris &= (a[..., 0] > 130) & (a[..., 0] > a[..., 2] * 2)
    grietas = naranja.copy()
    grietas[ojo[1]:ojo[3], ojo[0]:ojo[2]] = False

    def resplandor(mascara_bool, color, halo, fuerza):
        m = Image.fromarray((mascara_bool * 255).astype(np.uint8))
        ancho = m.filter(ImageFilter.GaussianBlur(halo)).point(lambda v: min(255, int(v * fuerza)))
        nucleo = m.filter(ImageFilter.GaussianBlur(0.6))
        return capa_color(Image.fromarray(np.maximum(np.array(ancho), np.array(nucleo))), color)

    lava = resplandor(grietas, (255, 112, 24), 5, 3.0)
    ojos_rojos = resplandor(iris, (255, 24, 24), 4, 5.0)
    ojo_ascua = resplandor(iris, (255, 160, 40), 2.5, 3.0)  # lo unico visible con pantalla en reposo

    # sin pila: se apaga, quedan las brasas
    gris = ImageEnhance.Color(base).enhance(0.18)
    apagado = ImageEnhance.Brightness(gris).enhance(0.55)
    return dict(base=base, dormido=dormido, parpado=parpado, lava=lava, ojos_rojos=ojos_rojos, ojo_ascua=ojo_ascua,
                apagado=apagado, fuego1=fuego1, fuego2=fuego2), ojo


def silueta(img):
    """Transparente solo el fondo negro de afuera; lo oscuro dentro del dragon se queda."""
    m = Image.fromarray(((np.array(img.convert("RGB")).max(axis=2) > 13) * 255).astype(np.uint8))
    m = m.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    for esquina in ((0, 0), (LADO - 1, 0), (0, LADO - 1), (LADO - 1, LADO - 1), (LADO // 2, 0)):
        if m.getpixel(esquina) == 0:
            ImageDraw.floodfill(m, esquina, 128)
    return m.point(lambda v: 0 if v == 128 else 255).filter(ImageFilter.GaussianBlur(0.6))


def animacion_fuego(imgs):
    """La llamarada: sale de la boca, ondea y se apaga. El muñequito tuesta un malvavisco."""
    base = imgs["base"]
    zona = suave((-30, 175, 292, 385), 11)
    cuadros = []

    def montar(llama, alcance, mezcla, tostado):
        revelar = Image.new("L", (LADO, LADO), 0)
        d = ImageDraw.Draw(revelar)
        d.rectangle((alcance, 0, LADO, LADO), fill=int(255 * mezcla))
        revelar = revelar.filter(ImageFilter.GaussianBlur(14))
        revelar = Image.fromarray((np.array(revelar, float) * np.array(zona, float) / 255).astype(np.uint8))
        cuadro = Image.composite(llama, base, revelar).convert("RGBA")
        chico = mascota("cerrados" if tostado > 0.2 else "abiertos")
        cuadro.alpha_composite(chico, (MASCOTA_X, MASCOTA_Y))
        malvavisco(cuadro, tostado)
        return cuadro.convert("RGB")

    for i, alcance in enumerate((195, 160, 115, 65, 10)):
        cuadros.append(montar(imgs["fuego1"], alcance, 1.0, i * 0.04))
    for i in range(14):
        llama = ImageEnhance.Brightness(imgs["fuego1" if i % 2 else "fuego2"]).enhance(1.0 + 0.08 * math.sin(i * 2.1))
        cuadros.append(montar(llama, -40, 1.0, min(1.0, 0.2 + i / 13)))
    for mezcla in (0.75, 0.5, 0.28, 0.12):
        cuadros.append(montar(imgs["fuego2"], -40, mezcla, 1.0))
    boca = (204, 264)
    estallido = escenas.Estallido(LADO, boca)
    mascara_dragon = np.array(silueta(base), float) / 255
    # que cuadro de la llama de la boca acompaña a cada momento, radio y fuerza de la bola de fuego
    guion = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (3, 0, 0), (4, 45, 0.8), (5, 85, 1.0), (6, 140, 1.05),
             (7, 215, 1.1), (8, 300, 1.15), (9, 390, 1.2), (10, 470, 1.2), (11, 540, 1.15), (12, 560, 1.05),
             (13, 560, 0.9), (14, 540, 0.74), (15, 500, 0.6), (16, 450, 0.47), (17, 400, 0.35), (18, 330, 0.22),
             (19, 0, 0), (20, 0, 0), (21, 0, 0), (22, 0, 0)]
    finales = []
    for n, (i, radio, fuerza) in enumerate(guion):
        mezcla = 1.0 if n < 17 else max(0.0, 1 - (n - 16) / 7)
        capa = cuadros[min(i, len(cuadros) - 1)].convert("RGBA")
        encima = np.maximum(mascara_dragon, np.clip((np.array(capa.convert("RGB")).max(axis=2) - 34.0) / 70, 0, 1))
        alfa = np.array(zona, float) / 255 * mezcla * encima  # el fondo negro de la foto no tapa el mundo
        capa.putalpha(Image.fromarray((alfa * 255).astype(np.uint8)))
        lienzo = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        if n >= 4:  # el fuego alumbra todo el dragon
            brillo = Image.new("RGBA", (LADO, LADO), (255, 110, 20, 0))
            brillo.putalpha(Image.fromarray((mascara_dragon * 110 * max(0.0, 1 - (n - 4) / 19)).astype(np.uint8)))
            lienzo.alpha_composite(brillo)
        lienzo.alpha_composite(capa)
        if radio:
            subida = max(0, n - 12) * 22
            estallido.boca = (boca[0] - max(0, n - 4) * 3, boca[1] - subida)
            lienzo.alpha_composite(escenas.colorear_fuego(estallido.calor(n, radio, fuerza)))
        finales.append(lienzo)
    finales[-1] = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    finales[0].save(RES / "fuego.webp", save_all=True, append_images=finales[1:], duration=85, loop=1,
                    quality=72, method=3)
    return finales


NARIZ = (189, 237)


def deformar(img, aliento, fuerza):
    """Sube la cabeza e hincha el pecho sin cortar la imagen: cada punto se desplaza un poco."""
    a = np.array(img, np.float32)
    y, x = np.mgrid[0:LADO, 0:LADO].astype(np.float32)

    def zona(cx, cy, sx, sy):
        return np.exp(-(((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2) / 2)

    cabeza = zona(238, 205, 82, 78) * (1 - 0.8 * zona(105, 345, 75, 55))  # el hombro del muñequito casi no se mueve
    pecho = zona(318, 356, 62, 58)
    dx = (-1.2 * cabeza + (x - 318) * 0.045 * pecho) * aliento * fuerza
    dy = (-4.2 * cabeza + (y - 356) * 0.035 * pecho) * aliento * fuerza
    fx, fy = np.clip(x - dx, 0, LADO - 1.001), np.clip(y - dy, 0, LADO - 1.001)
    x0, y0 = fx.astype(int), fy.astype(int)
    px, py = (fx - x0)[..., None], (fy - y0)[..., None]
    salida = ((a[y0, x0] * (1 - px) + a[y0, x0 + 1] * px) * (1 - py)
              + (a[y0 + 1, x0] * (1 - px) + a[y0 + 1, x0 + 1] * px) * py)
    return Image.fromarray(np.clip(salida + 0.5, 0, 255).astype(np.uint8))


def textura(semilla):
    rnd = np.random.default_rng(semilla)
    fino = Image.fromarray((rnd.random((14, 14)) * 255).astype(np.uint8)).resize((96, 96), Image.BICUBIC)
    y, x = np.mgrid[0:96, 0:96]
    bola = np.clip(1 - np.hypot(x - 48, y - 48) / 46, 0, 1) ** 0.9
    return Image.fromarray((bola * (0.25 + 0.75 * np.array(fino) / 255) * 255).astype(np.uint8))


NUBES = [textura(n) for n in range(6)]


def humo(img, t, fuerza, subida):
    """Sale al exhalar (segunda mitad), se abre, sube y se deshace."""
    for k in range(11):
        edad = ((t - (0.46 + 0.045 * k)) % 1.0) / 0.62
        if edad >= 1:
            continue
        x = subida + NARIZ[0] - 78 * edad ** 0.85 + math.sin(k * 2.3 + edad * 5) * 7 * edad
        y = NARIZ[1] - 6 * edad - 46 * edad ** 2 + math.cos(k * 1.7) * 5 * edad
        tam = int(16 + 66 * edad)
        alfa = min(1.0, fuerza * 1.5 * min(1.0, edad * 6) * (1 - edad))
        nube = NUBES[k % 6].rotate(k * 47 + edad * 60).resize((tam, tam), Image.BILINEAR)
        capa = Image.new("RGBA", (tam, tam), (222, 216, 218, 0))
        capa.putalpha(nube.point(lambda v: int(v * alfa)))
        img.alpha_composite(capa, (int(x - tam / 2), int(y - tam / 2)))


def brasas_volando(img, t):
    """Bolitas de fuego que suben: centro casi blanco, halo naranja y estela."""
    rnd = random.Random(8)
    halo = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    nucleo = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    h, d = ImageDraw.Draw(halo), ImageDraw.Draw(nucleo)

    def donde(x, y, fase, edad):
        return x + math.sin(edad * 6.28 + fase * 9) * 9, y - 140 * edad

    for i in range(38):
        x, y, fase = rnd.uniform(40, 430), rnd.uniform(270, 445), rnd.random()
        r = rnd.uniform(2.6, 3.8) if i % 5 == 0 else rnd.uniform(1.2, 2.4)
        edad = (t + fase) % 1.0
        fuerza = min(1.0, math.sin(math.pi * edad) * 1.5)
        px, py = donde(x, y, fase, edad)
        for paso, atras in enumerate((0.07, 0.045, 0.022)):  # estela
            if edad > atras:
                ex, ey = donde(x, y, fase, edad - atras)
                q = r * (0.35 + 0.18 * paso)
                d.ellipse((ex - q, ey - q, ex + q, ey + q), fill=(255, 92, 10, int(fuerza * (60 + 45 * paso))))
        h.ellipse((px - r * 2.6, py - r * 2.6, px + r * 2.6, py + r * 2.6), fill=(255, 96, 0, int(215 * fuerza)))
        d.ellipse((px - r, py - r, px + r, py + r), fill=(255, 150, 20, int(255 * fuerza)))
        q = r * 0.55
        d.ellipse((px - q, py - q, px + q, py + q), fill=(255, 244, 190, int(255 * fuerza)))
    img.alpha_composite(halo.filter(ImageFilter.GaussianBlur(4.5)))
    img.alpha_composite(nucleo.filter(ImageFilter.GaussianBlur(0.6)))


def titilar(img, t):
    for i, (x, y) in enumerate(escenas.TITILAN):
        onda = math.sin(2 * math.pi * (t * (1 + i % 2) + (i * 0.37) % 1))
        if onda > -0.2:
            escenas.estrella(img, x, y, 0.25 + 0.95 * max(0.0, onda) ** 2)


def fugaz(img, avance):
    """Estrella fugaz que cruza el cielo (avance de 0 a 1)."""
    capa = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    x, y = 196 - 190 * avance, 104 + 120 * avance
    brillo = min(1.0, math.sin(math.pi * avance) * 1.6)
    for k in range(18, 0, -1):  # cola que se apaga
        a = int(235 * brillo * (1 - k / 19))
        d.line((x + k * 4.6, y - k * 2.9, x + (k - 1) * 4.6, y - (k - 1) * 2.9), fill=(190, 214, 255, a),
               width=3 if k < 7 else 2)
    img.alpha_composite(capa.filter(ImageFilter.GaussianBlur(0.7)))
    escenas.estrella(img, x, y, 1.3 * brillo)


def canto(rgb, alfa, dx, dy, color, fuerza):
    """Luz de contorno: ilumina las orillas que miran hacia (dx, dy)."""
    vecino = np.roll(alfa, (-dy, -dx), axis=(0, 1))
    borde = alfa * (1 - vecino)
    borde = np.array(Image.fromarray((borde * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6)), float) / 255
    luz = np.clip(borde * fuerza, 0, 1)[..., None] * alfa[..., None]
    return 255 - (255 - rgb) * (1 - luz * np.array(color, float) / 255)


def animacion_viva(imgs, nombre, momento="noche", dormido=False):
    """Un respiro completo que se repite mientras la pantalla esta encendida."""
    total = 36
    luz = escenas.TONOS[momento][4]
    cuadros = []
    for n in range(total):
        t = n / total
        aliento = (1 - math.cos(2 * math.pi * t)) / 2
        base = (imgs["dormido"] if dormido else imgs["base"]).convert("RGBA")
        lava = imgs["lava"].copy()
        peso = (0.05 + 0.3 * aliento) if dormido else (0.15 + 0.75 * aliento)
        lava.putalpha(lava.getchannel("A").point(lambda v: int(v * peso)))
        base.alpha_composite(lava)
        if not dormido and n in (17, 18):  # parpadea
            base.alpha_composite(imgs["parpado"])
        elif not dormido:
            ascua = imgs["ojo_ascua"].copy()
            ascua.putalpha(ascua.getchannel("A").point(lambda v: int(v * (0.25 + 0.55 * aliento))))
            base.alpha_composite(ascua)
        if dormido and 22 <= n < 31:
            asoma = imgs["ojo_ascua"].copy()
            peso_ojo = 0.85 * math.sin(math.pi * (n - 21.5) / 9.5)
            asoma.putalpha(asoma.getchannel("A").point(lambda v: int(v * peso_ojo)))
            base.alpha_composite(asoma)
        cuadro = deformar(base.convert("RGB"), aliento, 1.4 if dormido else 1.1)
        mascara = silueta(cuadro)
        alfa = np.array(mascara, float) / 255
        rgb = np.array(cuadro, float)
        if dormido:
            rgb *= 0.72
        rgb = canto(rgb, alfa, 6, -5, luz, 1.1)                          # luz del cielo, arriba a la derecha
        rgb = canto(rgb, alfa, -5, 4, (255, 96, 20), 0.5 + 0.35 * aliento)  # la lava, abajo a la izquierda
        dragon_luz = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
        dragon_luz.putalpha(mascara)
        lienzo = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        titilar(lienzo, t)
        if momento != "dia" and 20 <= n < 30:
            fugaz(lienzo, (n - 20) / 10)
        lienzo.alpha_composite(dragon_luz)
        humo(lienzo, t, 0.5 if dormido else 0.9, -1)
        if not dormido:
            brasas_volando(lienzo, t)
        cuadros.append(lienzo.crop((0, 100, LADO, LADO)))
    cuadros[0].save(RES / f"{nombre}.webp", save_all=True, append_images=cuadros[1:],
                    duration=170 if dormido else 110, loop=0, quality=76, method=3)
    return cuadros


def animacion_despertar(imgs):
    """Al levantar la muñeca: sale de la sombra, primero los ojos y la lava."""
    mascara = np.array(silueta(imgs["base"]), float) / 255
    cuadros = []
    total = 13
    for n in range(total):
        t = n / (total - 1)
        sombra = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        sombra.putalpha(Image.fromarray((mascara * 255 * min(1.0, max(0.0, 1 - (t - 0.35) / 0.6))).astype(np.uint8)))
        for capa, fuerza in ((imgs["lava"], math.sin(math.pi * min(1.0, t * 1.05)) * 1.0),
                             (imgs["ojo_ascua"], min(1.0, t * 5) * min(1.0, (1 - t) * 3.5))):
            c = capa.copy()
            c.putalpha(c.getchannel("A").point(lambda v: int(v * max(0.0, fuerza))))
            sombra.alpha_composite(c)
        cuadros.append(sombra.crop((0, 100, LADO, LADO)))
    cuadros[0].save(RES / "despertar.webp", save_all=True, append_images=cuadros[1:], duration=80, loop=1,
                    quality=80, method=3)


# ------------------------------------------------------------------ otras reacciones al tocarlo
def corazon(d, x, y, r, color):
    d.ellipse((x - r, y - r * 0.9, x, y + r * 0.2), fill=color)
    d.ellipse((x, y - r * 0.9, x + r, y + r * 0.2), fill=color)
    d.polygon([(x - r * 0.96, y - r * 0.12), (x + r * 0.96, y - r * 0.12), (x, y + r)], fill=color)


def vestido(img_rgb, mascara=None):
    """La foto recortada y con la misma luz de contorno del dragon vivo."""
    mascara = silueta(img_rgb)
    alfa = np.array(mascara, float) / 255
    rgb = canto(np.array(img_rgb, float), alfa, 6, -5, escenas.TONOS["noche"][4], 1.1)
    rgb = canto(rgb, alfa, -5, 4, (255, 96, 20), 0.6)
    out = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).convert("RGBA")
    out.putalpha(mascara)
    return out


def capa_con(img, peso):
    c = img.copy()
    c.putalpha(c.getchannel("A").point(lambda v: int(v * max(0.0, min(1.0, peso)))))
    return c


def guardar_reaccion(cuadros, nombre):
    cuadros[-1] = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    cuadros[0].save(RES / f"{nombre}.webp", save_all=True, append_images=cuadros[1:], duration=90, loop=1,
                    quality=76, method=3)


def bufido(imgs):
    """Resopla una nube de humo enorme."""
    rnd = random.Random(21)
    nubes = [(rnd.random(), rnd.uniform(-1, 1), rnd.uniform(-1, 1), k) for k in range(30)]
    cuadros = []
    for n in range(26):
        t = n / 25
        mesa = Image.new("RGBA", (LADO + 400, LADO + 400), (0, 0, 0, 0))
        for fase, vx, vy, k in nubes:
            edad = (t - fase * 0.32) / 0.66
            if not 0 < edad < 1:
                continue
            x = NARIZ[0] - 4 - 150 * edad ** 0.7 * (0.7 + 0.3 * vx) + 45 * vy * edad
            y = NARIZ[1] + 70 * vy * edad - 55 * edad ** 2 + 35 * vx * edad
            tam = int(22 + 200 * edad)
            alfa = min(1.0, min(1.0, edad * 8) * (1 - edad) * 1.25)
            nube = NUBES[k % 6].rotate(k * 37 + edad * 80).resize((tam, tam), Image.BILINEAR)
            capa = Image.new("RGBA", (tam, tam), (226, 220, 230, 0))
            capa.putalpha(nube.point(lambda v: int(v * alfa)))
            mesa.alpha_composite(capa, (int(x - tam / 2) + 200, int(y - tam / 2) + 200))
        if 0.03 < t < 0.3:
            d = ImageDraw.Draw(mesa)
            for r, a in ((13, 70), (7, 150), (3, 255)):
                d.ellipse((NARIZ[0] - r + 200, NARIZ[1] - r + 200, NARIZ[0] + r + 200, NARIZ[1] + r + 200),
                          fill=(255, 140, 40, a))
        cuadros.append(mesa.crop((200, 200, 200 + LADO, 200 + LADO)))
    guardar_reaccion(cuadros, "bufido")


def poder(imgs):
    """Se enciende por dentro: la lava arde, caen rayos y sale una onda."""
    fuera = 1 - np.array(silueta(imgs["base"]), float) / 255
    rnd = random.Random(12)
    rayos = []
    for x0 in (62, 118, 384, 420, 90):
        puntos = [(x0, 40)]
        while puntos[-1][1] < 330:
            x, y = puntos[-1]
            puntos.append((x + rnd.randint(-26, 26), y + rnd.randint(22, 40)))
        rayos.append(puntos)
    cuadros = []
    for n in range(26):
        t = n / 25
        fuerza = min(1.0, t * 4) * min(1.0, (1 - t) * 3)
        base = imgs["base"].convert("RGBA")
        for _ in range(3):
            base.alpha_composite(capa_con(imgs["lava"], fuerza))
        base.alpha_composite(capa_con(imgs["ojo_ascua"], fuerza))
        lienzo = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        electrico = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        d = ImageDraw.Draw(electrico)
        for k, puntos in enumerate(rayos):
            if (n + k * 3) % 7 < 2 and 0.1 < t < 0.85:
                d.line(puntos, fill=(120, 170, 255, 255), width=8)
                d.line(puntos, fill=(255, 255, 255, 255), width=3)
        halo = electrico.filter(ImageFilter.GaussianBlur(7))
        halo.alpha_composite(electrico)
        a = np.array(halo)
        a[..., 3] = (a[..., 3] * fuera).astype(np.uint8)  # los rayos caen detras de el
        lienzo.alpha_composite(Image.fromarray(a, "RGBA"))
        temblor = int(round(4 * math.sin(n * 2.4) * fuerza))
        lienzo.alpha_composite(capa_con(vestido(base.convert("RGB")), min(1.0, fuerza * 2.5)), (max(0, temblor), 0))
        ondas = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        d = ImageDraw.Draw(ondas)
        for k in range(3):
            edad = (t - 0.18 - k * 0.16) / 0.5
            if 0 < edad < 1:
                r = 40 + 280 * edad
                d.ellipse((270 - r, 250 - r, 270 + r, 250 + r), outline=(255, 150, 50, int(230 * (1 - edad))),
                          width=int(4 + 8 * (1 - edad)))
        lienzo.alpha_composite(ondas.filter(ImageFilter.GaussianBlur(2.5)))
        destello = {6: 150, 7: 70, 16: 110, 17: 50}.get(n, 0)
        if destello:
            lienzo.alpha_composite(Image.new("RGBA", (LADO, LADO), (210, 228, 255, destello)))
        cuadros.append(lienzo)
    guardar_reaccion(cuadros, "poder")


def carino(imgs):
    """Lo acaricias: cierra los ojos contento y salen corazones."""
    base = imgs["base"].convert("RGBA")
    base.alpha_composite(imgs["parpado"])
    rnd = random.Random(30)
    corazones = [(rnd.uniform(70, 390), rnd.uniform(220, 340), rnd.random(), rnd.uniform(9, 19)) for _ in range(16)]
    cuadros = []
    for n in range(28):
        t = n / 27
        visible_ = min(1.0, t * 7) * min(1.0, (1 - t) * 4)
        cara = vestido(deformar(base.convert("RGB"), (1 - math.cos(4 * math.pi * t)) / 2, 1.3))
        lienzo = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        lienzo.alpha_composite(capa_con(cara, min(1.0, visible_ * 2)))
        capa = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        d = ImageDraw.Draw(capa)
        for x, y, fase, r in corazones:
            edad = (t - fase * 0.45) / 0.55
            if 0 < edad < 1:
                px, py = x + 14 * math.sin(edad * 7 + fase * 9), y - 170 * edad
                a = int(255 * min(1.0, math.sin(math.pi * edad) * 1.7))
                q = r * min(1.0, 0.4 + edad * 2)
                corazon(d, px, py, q, (255, 70, 110, a))
                d.ellipse((px - q * 0.65, py - q * 0.6, px - q * 0.25, py - q * 0.2), fill=(255, 200, 215, a))
        halo = capa.filter(ImageFilter.GaussianBlur(5))
        lienzo.alpha_composite(halo)
        lienzo.alpha_composite(capa)
        cuadros.append(lienzo)
    guardar_reaccion(cuadros, "carino")


# ------------------------------------------------------------------ condiciones
H, S, BAT, PASOS, PULSO = "[HOUR_0_23]", "[SECOND]", "[BATTERY_PERCENT]", "[STEP_COUNT]", "[HEART_RATE]"
CARGA = "[BATTERY_CHARGING_STATUS]"
# De noche duerme. Se despierta si andas de pie (150 pasos desde la medianoche) o si se te acelera el pulso.
LEVANTADO = f"({H} < 7 && {PASOS} >= 150)"
DUERME = f"(({H} >= 23 || {H} < 7) && ({CARGA} || (!{LEVANTADO} && {PULSO} < 130)))"
DESPIERTO = f"(!{DUERME})"
BAJA = f"({DESPIERTO} && !{CARGA} && {BAT} < 20)"
COME = f"({DESPIERTO} && {CARGA})"
VIVO = f"({DESPIERTO} && ({CARGA} || {BAT} >= 20))"
AGITADO = f"({VIVO} && {PULSO} >= 130)"
LLUEVE = ("([WEATHER.IS_AVAILABLE] && ([WEATHER.CONDITION] == 4 || [WEATHER.CONDITION] == 6 || "
          "[WEATHER.CONDITION] == 9 || [WEATHER.CONDITION] == 12))")


FRASES = ["¿qué onda?", "¡ánimo, bro!", "tú puedes", "respira hondo", "¿y el código?", "git commit ya",
          "cero bugs hoy", "compila, bro", "platicamos?", "tócalo, anda", "¡dragonzote!", "yo lo cuido",
          "toma agua", "estírate"]
POR_HORA = [(f"({H} < 6)", ["¿sin sueño?", "ya duérmete", "modo búho", "un bug más...", "mañana sigues"]),
            (f"({H} >= 6 && {H} < 12)", ["buen día", "a darle", "¿desayunaste?", "café y código", "hoy se puede"]),
            (f"({H} >= 12 && {H} < 19)", ["¡a comer!", "¿cómo vas?", "no te rindas", "pausa cortita", "a caminar"]),
            (f"({H} >= 19)", ["buen trabajo", "ya descansa", "baja la luz", "¿cenaste?", "mañana más"])]


def mensajes():
    """Lo que dice el muñequito segun la situacion; cambia de frase cada 15 segundos."""
    turno = "([MINUTE] * 4 + ([SECOND] - ([SECOND] % 15)) / 15)"
    mitad = f"(({turno} - ({turno} % 2)) / 2)"
    salida = []

    def agregar(frases, condiciones, indice=turno):
        for i, frase in enumerate(frases):
            salida.append((frase, "(" + " && ".join(condiciones + [f"({indice} % {len(frases)}) == {i}"]) + ")"))

    # 1) situaciones que mandan sobre todo lo demas
    antes = []
    for cuando, frases in (
            (DUERME, ["zzz...", "zzz... merge", "shhh...", "sueña fuego", "5 min más..."]),
            (BAJA, ["¡cárgame!", "me apago...", "poca pila"]),
            (f"({COME} && {BAT} >= 95)", ["¡ya estoy!", "pila llena"]),
            (COME, ["recargando", "ñam, energía", "ya casi"]),
            (AGITADO, ["¡qué pulso!", "calma, bro", "respira"])):
        agregar(frases, [cuando] + [f"!{a}" for a in antes])
        antes.append(cuando)
    libre = [f"!{a}" for a in antes]

    # 2) turnos pares: platica suelta
    hay = "([UNREAD_NOTIFICATION_COUNT] > 0)"
    agregar(["tienes avisos", "te escribieron", "¡mensaje!"], libre + [f"({turno} % 2) == 0", hay])
    agregar(FRASES, libre + [f"({turno} % 2) == 0", f"!{hay}"], mitad)

    # 3) uno de cada cuatro: comenta lo que esta pasando (si no pasa nada, algo de la hora)
    temp = "[WEATHER.TEMPERATURE]"
    noches = []
    for cuando, frases in (
            (LLUEVE, ["llueve, ojo", "¿paraguas?"]),
            (LEVANTADO, ["¿otra vez tú?", "ya te vi", "a la cama"]),
            (f"({BAT} < 35)", ["queda poca", "¿y el cable?"]),
            (f"({PASOS} >= 6000)", ["¡leyenda!", "¡máquina!"]),
            (f"({PASOS} >= 3000)", ["¡vas bien!", "no pares"]),
            (f"([WEATHER.IS_AVAILABLE] && {temp} >= 30)", ["¡qué calorón!", "hidrátate"]),
            (f"([WEATHER.IS_AVAILABLE] && {temp} <= 10)", ["¡qué frío!", "abrígate"]),
            (f"([DAY_OF_WEEK] == 6 && {H} >= 6)", ["¡es viernes!", "casi finde"]),
            (f"(([DAY_OF_WEEK] == 7 || [DAY_OF_WEEK] == 1) && {H} >= 6)", ["¡finde!", "relájate"]),
            (f"([DAY_OF_WEEK] == 2 && {H} >= 6)", ["lunes... uf", "arrancamos"])):
        agregar(frases, libre + [f"({turno} % 4) == 1", cuando] + [f"!{a}" for a in noches], mitad)
        noches.append(cuando)
    nada = [f"!{a}" for a in noches]
    for hora, frases in POR_HORA:
        agregar(frases, libre + [f"({turno} % 4) == 3", hora], mitad)
        agregar(frases, libre + [f"({turno} % 4) == 1", hora] + nada, mitad)
    return salida


# ------------------------------------------------------------------ XML
def escapar(v):
    return v.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def cambio(destino, valor):
    return f'<Transform target="{destino}" value="{escapar(valor)}" />'


def visible(cuando, alfa="255"):
    return cambio("alpha", f"{cuando} ? ({alfa}) : 0")


OCULTO = '<Variant mode="AMBIENT" target="alpha" value="0" />'


def grupo(nombre, x, y, w, h, interior, extra=""):
    return f'<Group x="{x}" y="{y}" width="{w}" height="{h}" name="{nombre}">{extra}{interior}</Group>'


def imagen(recurso, w=LADO, h=LADO):
    return f'<PartImage x="0" y="0" width="{w}" height="{h}"><Image resource="{recurso}" /></PartImage>'


def texto(w, h, contenido, tam, color, fuente="SYNC_TO_DEVICE", alinear="CENTER", peso="NORMAL"):
    return (f'<PartText x="0" y="0" width="{w}" height="{h}"><Text align="{alinear}">'
            f'<Font family="{fuente}" size="{tam}" weight="{peso}" color="{color}">{contenido}</Font></Text></PartText>')


def guardar_pieza(nombre, img):
    """Recorta una capa transparente a lo dibujado y devuelve como colocarla."""
    caja = img.getbbox()
    img.crop(caja).save(RES / f"{nombre}.png", optimize=True)
    return caja[0], caja[1], caja[2] - caja[0], caja[3] - caja[1]


def pieza(piezas, nombre, extra="", dx=0, dy=0):
    x, y, w, h = piezas[nombre]
    return grupo(f"g_{nombre}", x + dx, y + dy, w, h, imagen(nombre, w, h), extra)


NOCHE = f"({H} >= 19 || {H} < 7)"
OCASO = f"({H} >= 17 && {H} < 19)"


def por_momento(antes, hacer):
    """Escoge por la hora (noche, ocaso o dia) despues de los casos de `antes`."""
    casos = antes + [("noche", NOCHE, hacer("noche")), ("ocaso", OCASO, hacer("ocaso"))]
    expresiones = "".join(f'<Expression name="{n}"><![CDATA[{e}]]></Expression>' for n, e, _ in casos)
    comparar = "".join(f'<Compare expression="{n}">{x}</Compare>' for n, _, x in casos)
    return f'<Condition><Expressions>{expresiones}</Expressions>{comparar}<Default>{hacer("dia")}</Default></Condition>'


REACCIONES = ("fuego", "poder", "carino", "bufido")
TURNO_TOQUE = "(([MINUTE] * 3 + ([SECOND] - ([SECOND] % 20)) / 20) % 4)"


def reaccion(lado):
    """Solo existe la reaccion de turno; se reproduce al tocar."""
    def una(nombre):
        return (f'<PartAnimatedImage x="0" y="0" width="{lado}" height="{lado}" name="toque_{nombre}">'
                '<AnimationController play="TAP" beforePlaying="HIDE" afterPlaying="HIDE" />'
                f'<AnimatedImage resource="{nombre}" format="WEBP" /></PartAnimatedImage>')

    casos = list(enumerate(REACCIONES[:-1]))
    expresiones = "".join(f'<Expression name="r{i}"><![CDATA[{TURNO_TOQUE} == {i}]]></Expression>' for i, _ in casos)
    comparar = "".join(f'<Compare expression="r{i}">{una(n)}</Compare>' for i, n in casos)
    return (f'<Condition><Expressions>{expresiones}</Expressions>{comparar}'
            f'<Default>{una(REACCIONES[-1])}</Default></Condition>')


def xml(p, medidas):
    escena = []
    def respira(recurso):
        return (f'<PartAnimatedImage x="0" y="100" width="450" height="350" name="p_{recurso}">'
                '<AnimationController play="ON_VISIBLE" repeat="TRUE" beforePlaying="FIRST_FRAME" '
                f'afterPlaying="FIRST_FRAME" /><AnimatedImage resource="{recurso}" format="WEBP" /></PartAnimatedImage>')

    escena.append(por_momento([("duerme", DUERME, respira("sueno")), ("sinPila", BAJA, imagen("apagado"))],
                              lambda m: respira("viva_" + m)))
    escena.append(grupo("latido", 0, 0, LADO, LADO, pieza(p, "lava"), visible(COME, f"({S} % 2) == 0 ? 255 : 60")))
    escena.append(grupo("brasas", 0, 0, LADO, LADO, pieza(p, "lava"), visible(BAJA, f"({S} % 3) == 0 ? 80 : 30")))

    escena.append(grupo("despierta", 0, 100, LADO, 350,
                        '<PartAnimatedImage x="0" y="0" width="450" height="350" name="despertar">'
                        '<AnimationController play="ON_VISIBLE" beforePlaying="HIDE" afterPlaying="HIDE" />'
                        '<AnimatedImage resource="despertar" format="WEBP" /></PartAnimatedImage>', visible(VIVO)))

    # ojos rojos cuando el pulso sube
    escena.append(pieza(p, "ojos_rojos", visible(f"({AGITADO} && (({S} % 7) != 3))")))

    # el muñequito en el hombro
    escena.append(pieza(p, "chico", visible(f"({VIVO} && (({S} % 9) != 4) && (({S} % 11) > 1))"),
                        dy=0))
    escena.append(pieza(p, "chico_saluda", visible(f"({VIVO} && (({S} % 11) <= 1))")))
    escena.append(pieza(p, "chico_dormido", visible(f"({DUERME} || {BAJA} || ({VIVO} && (({S} % 9) == 4) && (({S} % 11) > 1)))")))
    for i, (dx, dy, tam) in enumerate(((0, 0, 17), (12, -15, 21), (28, -33, 26))):
        escena.append(grupo(f"z{i}", MASCOTA_X + 50 + dx, MASCOTA_Y - 14 + dy, 30, 32,
                            texto(30, 32, "z", tam, "#AFC4FF"), visible(f"({DUERME} && (({S} % 4) > {i}))")))

    # globo de texto
    globo = ('<PartDraw x="0" y="0" width="150" height="40">'
             '<RoundRectangle x="1" y="1" width="148" height="30" cornerRadiusX="15" cornerRadiusY="15">'
             '<Fill color="#D9141413" /><Stroke color="#D97757" thickness="2" /></RoundRectangle>'
             '<Line startX="86" startY="31" endX="80" endY="39"><Stroke color="#D97757" thickness="2" /></Line>'
             '</PartDraw>')
    dichos = "".join(grupo(f"dice{i}", 0, 2, 150, 30, texto(150, 30, d, 18, "#F4EEE2", "jbmono"), visible(c))
                     for i, (d, c) in enumerate(mensajes()))
    burbuja = (grupo("globo", 34, 254, 150, 40, grupo("aRatos", 0, 0, 150, 40, globo + dichos,
                        visible(f"(({S} % 15) < 7 || {BAJA})"))))

    # al tocar al dragon reacciona distinto cada 20 s (si duerme, se despierta; sin pila no puede)
    escena.append(grupo("reaccion", 0, 0, LADO, LADO, reaccion(LADO), visible(f"({DUERME} || {VIVO})")))

    escena.append(grupo("tocaChico", MASCOTA_X - 8, MASCOTA_Y - 6, 70, 52, f'<Launch target="{CHAT}" />'))

    mundo = por_momento([("duerme", DUERME, imagen("fondo_noche"))], lambda m: imagen("fondo_" + m))
    partes = [disenos.escena(medidas, "\n            ".join(escena), burbuja, fondo=mundo)]
    # en reposo solo queda el ojo abierto en la oscuridad
    x, y, w, h = p["ojo_ascua"]
    partes.append(grupo("acecha", x, y, w, h, imagen("ojo_ascua", w, h),
                        '<Variant mode="AMBIENT" target="alpha" value="255" />' + visible("(0 == 1)")))
    boton = ('<PartDraw x="0" y="0" width="108" height="36"><RoundRectangle x="1" y="1" width="106" height="34" '
             'cornerRadiusX="17" cornerRadiusY="17"><Fill color="#C0000000" /><Stroke color="#8A4A22" thickness="2" />'
             '</RoundRectangle></PartDraw>' + grupo("letraApps", 0, 3, 108, 30, texto(108, 30, "apps", 22, "#FFD9B0")))
    partes.append(grupo("botonApps", 171, 402, 108, 36, f'<Launch target="{APPS}" />' + OCULTO + boton))

    return ('<?xml version="1.0" encoding="utf-8"?>\n<WatchFace width="450" height="450">\n'
            '    <Metadata key="CLOCK_TYPE" value="DIGITAL" />\n'
            '    <Metadata key="PREVIEW_TIME" value="10:10:00" />\n'
            + disenos.cabecera(medidas) +
            '    <Scene backgroundColor="#000000">\n        ' + "\n        ".join(partes) +
            "\n    </Scene>\n</WatchFace>\n")


def proyecto():
    base_p = RAIZ / "caratula-claude"
    if DESTINO.exists():
        shutil.rmtree(DESTINO)
    for sub in ("res/raw", "res/xml", "res/drawable-nodpi", "res/font"):
        (DESTINO / sub).mkdir(parents=True, exist_ok=True)
    manifiesto = (base_p / "AndroidManifest.xml").read_text(encoding="utf-8")
    manifiesto = manifiesto.replace('package="mx.local.caratulaclaude"', 'package="mx.local.caratuladragon"')
    manifiesto = manifiesto.replace('android:label="Claude Code"', 'android:label="Dragon"')
    manifiesto = manifiesto.replace('format.version" android:value="1"', 'format.version" android:value="2"')
    manifiesto = manifiesto.replace('android:minSdkVersion="33"', 'android:minSdkVersion="34"')
    (DESTINO / "AndroidManifest.xml").write_text(manifiesto, encoding="utf-8")
    for ruta in ("compilar.ps1", "res/font/jbmono.ttf"):
        shutil.copy(base_p / ruta, DESTINO / ruta)

    imgs, _ = derivadas()
    apagado = imgs["apagado"].convert("RGBA")
    apagado.putalpha(silueta(imgs["base"]))
    apagado.save(RES / "apagado.png", optimize=True)
    medidas = disenos.preparar(DESTINO)
    piezas = {n: guardar_pieza(n, imgs[n]) for n in ("parpado", "lava", "ojos_rojos", "ojo_ascua")}
    for nombre, chico in (("chico", mascota()), ("chico_saluda", mascota(brazo=True)),
                          ("chico_dormido", mascota("cerrados"))):
        lienzo = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
        lienzo.alpha_composite(chico, (MASCOTA_X, MASCOTA_Y))
        piezas[nombre] = guardar_pieza(nombre, lienzo)
    animacion_fuego(imgs)
    for momento in escenas.MOMENTOS:
        escenas.fondo(momento).save(RES / f"fondo_{momento}.png", optimize=True)
        animacion_viva(imgs, f"viva_{momento}", momento)
    animacion_viva(imgs, "sueno", "noche", dormido=True)
    animacion_despertar(imgs)
    for hacer in (poder, carino, bufido):
        hacer(imgs)
    (DESTINO / "res/raw/watchface.xml").write_text(xml(piezas, medidas), encoding="utf-8")

    vista = imgs["base"].convert("RGBA")
    vista.putalpha(silueta(imgs["base"]))
    vista.alpha_composite(mascota(), (MASCOTA_X, MASCOTA_Y))
    disenos.previa(vista, escenas.fondo("noche")).save(RES / "preview.png")


if __name__ == "__main__":
    proyecto()
    print("listo")

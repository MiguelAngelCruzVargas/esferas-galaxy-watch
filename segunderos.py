"""Un segundero distinto para cada caratula. Ejecutado solo, reemplaza el de Claude y Neon."""
import math
import re
from pathlib import Path

C = 225  # centro de la caratula de 450 x 450


def punto(grados, radio):
    """Coordenadas de un punto del borde; 0 grados es las 12 y avanza como el reloj."""
    a = math.radians(grados)
    return C + radio * math.sin(a), C - radio * math.cos(a)


def circulo(grados, radio, diametro, color):
    x, y = punto(grados, radio)
    return (f'<Ellipse x="{x - diametro / 2:.1f}" y="{y - diametro / 2:.1f}" '
            f'width="{diametro:.1f}" height="{diametro:.1f}"><Fill color="{color}" /></Ellipse>')


def linea(grados, desde, hasta, grosor, color):
    x1, y1 = punto(grados, desde)
    x2, y2 = punto(grados, hasta)
    return (f'<Line startX="{x1:.1f}" startY="{y1:.1f}" endX="{x2:.1f}" endY="{y2:.1f}">'
            f'<Stroke color="{color}" thickness="{grosor}" cap="ROUND" /></Line>')


def argb(rgb, alfa):
    return "#%02X%02X%02X%02X" % (alfa, *rgb)


def mezcla(a, b, f):
    return tuple(int(x + (y - x) * f) for x, y in zip(a, b))


def pieza(grados, radio, caja, dibujo, segundo):
    """Una marca en su propia caja; si se da el segundo, aparece cuando el reloj llega a el."""
    x, y = punto(grados, radio)
    x0, y0 = round(x - caja / 2), round(y - caja / 2)
    animacion = (f'<Transform target="alpha" value="[SECOND] &gt;= {segundo} ? 255 : 0" />'
                 if segundo is not None else "")
    return (f'<PartDraw x="{x0}" y="{y0}" width="{caja}" height="{caja}">{animacion}'
            f'{dibujo(x - x0, y - y0, math.radians(grados))}</PartDraw>')


def cuadro(lado, color):
    return lambda x, y, a: (f'<Rectangle x="{x - lado / 2:.1f}" y="{y - lado / 2:.1f}" width="{lado}" '
                            f'height="{lado}"><Fill color="{color}" /></Rectangle>')


def barra(largo, grosor, color, tangente=False):
    """Linea centrada en el punto: radial (hacia el centro) o siguiendo la orilla."""
    def dibujar(x, y, a):
        dx, dy = (math.cos(a), math.sin(a)) if tangente else (math.sin(a), -math.cos(a))
        m = largo / 2
        return (f'<Line startX="{x - dx * m:.1f}" startY="{y - dy * m:.1f}" '
                f'endX="{x + dx * m:.1f}" endY="{y + dy * m:.1f}">'
                f'<Stroke color="{color}" thickness="{grosor}" cap="ROUND" /></Line>')
    return dibujar


def tono(paradas, f):
    tramos = len(paradas) - 1
    i = min(int(f * tramos), tramos - 1)
    return argb(mezcla(paradas[i], paradas[i + 1], f * tramos - i), 255)


def armar(riel, llenado, cabeza, extra=""):
    """Riel apagado, piezas que se van encendiendo y una cabeza en el segundo actual."""
    return f'''<Group x="0" y="0" width="450" height="450" name="segundos">
            <Variant mode="AMBIENT" target="alpha" value="0" />
            {"".join(riel)}
            {"".join(llenado)}
            <Group x="0" y="0" width="450" height="450" name="cabeza" pivotX="0.5" pivotY="0.5">
                <Transform target="angle" value="[SECOND] * 6" />
                <PartDraw x="0" y="0" width="450" height="450">{"".join(cabeza)}</PartDraw>{extra}
            </Group>
        </Group>'''


def claude():
    """Bloques de pixeles que van llenando la orilla."""
    colores = [(150, 78, 52), (217, 119, 87), (244, 176, 140)]
    riel = [pieza(k * 6, 214, 24, cuadro(7, "#33302C"), None) for k in range(60)]
    lleno = [pieza(k * 6, 214, 24, cuadro(15, tono(colores, k / 59)), k) for k in range(60)]
    cabeza = ['<Rectangle x="213" y="0" width="24" height="24"><Fill color="#F0EEE6" /></Rectangle>']
    return armar(riel, lleno, cabeza)


def gemini():
    """Anillo en degradado azul, morado y rosa, con el destello al frente."""
    colores = [(66, 133, 244), (155, 114, 203), (217, 101, 112), (155, 114, 203)]
    riel = [pieza(k * 6, 214, 30, barra(8, 13, "#1D2238", True), None) for k in range(60)]
    lleno = [pieza(k * 6, 214, 38, barra(14, 15, tono(colores, k / 59), True), k) for k in range(60)]
    estrella = '''
                <PartImage x="208" y="-3" width="34" height="34"><Image resource="destello" /></PartImage>'''
    return armar(riel, lleno, [circulo(0, 214, 24, "#FF0B0D18")], estrella)


def chatgpt():
    """Onda de voz que va llenando la orilla."""
    colores = [(14, 130, 102), (25, 201, 156), (170, 240, 218)]
    riel = [pieza(k * 6, 212, 20, barra(5, 6, "#454545"), None) for k in range(60)]
    lleno = []
    for k in range(60):
        largo = 9 + 17 * abs(math.sin(k * 1.9) * math.cos(k * 0.55))
        lleno.append(pieza(k * 6, 224 - largo / 2 - 2, 36, barra(round(largo), 10, tono(colores, k / 59)), k))
    return armar(riel, lleno, [linea(0, 221, 190, 9, "#FFFFFFFF")])


def neon():
    """Marcas de neon de cian a rosa."""
    colores = [(76, 201, 240), (130, 90, 235), (247, 37, 133)]
    riel = [pieza(k * 6, 213, 24, barra(10, 5, "#222B40"), None) for k in range(60)]
    lleno = [pieza(k * 6, 213, 34, barra(18, 9, tono(colores, k / 59)), k) for k in range(60)]
    return armar(riel, lleno, [circulo(0, 213, 22, "#554CC9F0"), circulo(0, 213, 12, "#FFFFFFFF")])


def reemplazar(ruta, nuevo):
    """Cambia el grupo llamado 'segundos', contando los grupos anidados."""
    texto = Path(ruta).read_text(encoding="utf-8")
    inicio = re.search(r'<Group [^>]*name="segundos">', texto).start()
    nivel = 0
    for marca in re.finditer(r"<Group\b|</Group>", texto[inicio:]):
        nivel += 1 if marca.group().startswith("<Group") else -1
        if nivel == 0:
            fin = inicio + marca.end()
            Path(ruta).write_text(texto[:inicio] + nuevo + texto[fin:], encoding="utf-8")
            return
    raise SystemExit(f"No se encontro el segundero en {ruta}")


if __name__ == "__main__":
    raiz = Path(__file__).parent
    reemplazar(raiz / "caratula-claude/res/raw/watchface.xml", claude())
    reemplazar(raiz / "caratula/res/raw/watchface.xml", neon())
    print("listo")

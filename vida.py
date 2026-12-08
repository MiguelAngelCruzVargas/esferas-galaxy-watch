"""Animaciones: mascota de Claude y logo de ChatGPT. Ejecutado solo, anima la caratula Claude."""
import re
from pathlib import Path


def mascota():
    cuerpo = "#D97757"

    def rect(x, y, w, h, color=cuerpo, cambios=""):
        return (f'<Rectangle x="{x}" y="{y}" width="{w}" height="{h}">{cambios}'
                f'<Fill color="{color}" /></Rectangle>')

    def mover(destino, valor):
        return f'<Transform target="{destino}" value="{valor}" />'

    parpadeo = "([SECOND] % 7 == 0)"
    mirada = "((floor([SECOND] / 3) % 3) - 1) * 6"
    piezas = [rect(20, 6, 80, 54),
              # brazos: se levantan por turnos
              rect(4, 28, 16, 16, cambios=mover("y", "[SECOND] % 6 == 2 ? 14 : 28")),
              rect(100, 28, 16, 16, cambios=mover("y", "[SECOND] % 6 &gt; 3 ? 28 - ([SECOND] % 2) * 14 : 28"))]
    # patas: caminan alternadas
    for i, x in enumerate((26, 42, 70, 86)):
        par = "[SECOND]" if i % 2 == 0 else "([SECOND] + 1)"
        piezas.append(rect(x, 60, 8, 18, cambios=mover("height", f"18 - ({par} % 2) * 7")))
    for x in (36, 76):
        piezas.append(rect(x, 18, 8, 16, "#141413",
                           mover("x", f"{x} + {mirada}")
                           + mover("height", f"{parpadeo} ? 3 : 16")
                           + mover("y", f"{parpadeo} ? 26 : 18")))
    return f'''<Group x="165" y="38" width="120" height="86" name="mascota">
            <Variant mode="AMBIENT" target="alpha" value="0" />
            <Transform target="y" value="38 - ([SECOND] % 2) * 7" />
            <PartDraw x="0" y="0" width="120" height="86">{"".join(piezas)}</PartDraw>
        </Group>'''


def comentario():
    """La fecha alterna cada tanto con lo que 'esta haciendo' Claude."""
    def linea(nombre, color, alfa, contenido):
        return f'''
        <PartText x="45" y="248" width="360" height="38" name="{nombre}">
            <Transform target="alpha" value="{alfa}" />
            <Text align="CENTER">
                <Font family="jbmono" size="28" color="{color}">{contenido}</Font>
            </Text>
        </PartText>'''

    fecha = ('<Template>// %s %s %s<Parameter expression="[DAY_OF_WEEK_S]" />'
             '<Parameter expression="[DAY]" /><Parameter expression="[MONTH_S]" /></Template>')
    salida = linea("fecha", "#8C877D", "([SECOND] % 10) &lt; 7 ? 255 : 0", fecha)
    for i, palabra in enumerate(("* Pensando...", "* Compilando...", "* Creando...")):
        alfa = f"(([SECOND] % 10) &gt;= 7 &amp;&amp; (floor([SECOND] / 10) % 3) == {i}) ? 255 : 0"
        salida += linea(f"estado{i}", "#D97757", alfa, palabra)
    return salida.strip()


def logo_chatgpt():
    """Logo girando, con resplandor que late y ondas de voz a los lados."""
    barras = []
    for lado, inicio in ((-1, 160), (1, 280)):
        for i in range(4):
            x = inicio + lado * i * 15
            onda = f"(8 + 26 * abs(sin([SECOND] * 4 + {i * 1.1 + (lado > 0) * 0.6:.1f})) * {1 - i * 0.18:.2f})"
            barras.append(f'<RoundRectangle x="{x}" y="68" width="9" height="20" cornerRadiusX="4.5" cornerRadiusY="4.5">'
                          f'<Transform target="height" value="{onda}" /><Transform target="y" value="78 - {onda} / 2" />'
                          f'<Fill color="#{["FF19C99C", "D019C99C", "9019C99C", "5519C99C"][i]}" /></RoundRectangle>')
    return f'''
        <Group x="0" y="0" width="450" height="450" name="logoVivo">
            <Variant mode="AMBIENT" target="alpha" value="0" />
            <PartDraw x="177" y="30" width="96" height="96">
                <Transform target="alpha" value="[SECOND] % 2 == 0 ? 255 : 160" />
                <Ellipse x="0" y="0" width="96" height="96"><Fill color="#5510A37F" /></Ellipse>
                <Ellipse x="9" y="9" width="78" height="78"><Fill color="#8810A37F" /></Ellipse>
            </PartDraw>
            <PartDraw x="0" y="0" width="450" height="130">{"".join(barras)}</PartDraw>
            <PartImage x="192" y="45" width="66" height="66" pivotX="0.5" pivotY="0.5">
                <Transform target="angle" value="[SECOND] * 12" />
                <Image resource="logo" />
            </PartImage>
        </Group>'''


if __name__ == "__main__":
    ruta = Path(__file__).parent / "caratula-claude/res/raw/watchface.xml"
    texto = ruta.read_text(encoding="utf-8")
    for patron, nuevo in ((r'<Group [^>]*name="mascota">.*?</Group>', mascota()),
                          (r'<PartText [^>]*name="fecha">.*?</PartText>', comentario())):
        texto, veces = re.subn(patron, lambda _: nuevo, texto, count=1, flags=re.S)
        if veces != 1:
            raise SystemExit(f"No se encontro: {patron}")
    ruta.write_text(texto, encoding="utf-8")
    print("listo")

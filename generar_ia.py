"""Genera los proyectos de las caratulas Gemini y ChatGPT (imagenes y XML)."""
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

import segunderos
import vida

RAIZ = Path(__file__).parent
BASE = RAIZ / "caratula"

APPS = "mx.local.esfera/mx.local.esfera.MainActivity"


def degradado(lado, paradas):
    """Degradado diagonal entre varios colores."""
    tira = Image.new("RGB", (lado * 2, 1))
    tramos = len(paradas) - 1
    for x in range(lado * 2):
        pos = x / (lado * 2 - 1) * tramos
        i = min(int(pos), tramos - 1)
        f = pos - i
        tira.putpixel((x, 0), tuple(int(a + (b - a) * f) for a, b in zip(paradas[i], paradas[i + 1])))
    salida = Image.new("RGB", (lado, lado))
    for y in range(lado):
        salida.paste(tira.crop((y, 0, y + lado, 1)), (0, y))
    return salida


def destello(lado):
    """Estrella de cuatro puntas con lados curvos, rellena de azul a rosa."""
    grande = lado * 4
    c = grande / 2
    puntos = []
    for paso in range(361):
        import math
        t = math.radians(paso)
        coseno, seno = math.cos(t), math.sin(t)
        puntos.append((c + c * math.copysign(abs(coseno) ** 3, coseno),
                       c + c * math.copysign(abs(seno) ** 3, seno)))
    mascara = Image.new("L", (grande, grande), 0)
    ImageDraw.Draw(mascara).polygon(puntos, fill=255)
    mascara = mascara.resize((lado, lado), Image.LANCZOS)
    img = degradado(lado, [(66, 133, 244), (155, 114, 203), (217, 101, 112)]).convert("RGBA")
    img.putalpha(mascara)
    return img


def fondo_gemini():
    img = Image.new("RGB", (450, 450), (8, 9, 16))
    luz = Image.new("RGB", (450, 450), (0, 0, 0))
    d = ImageDraw.Draw(luz)
    d.ellipse((-90, 270, 230, 560), fill=(24, 52, 128))
    d.ellipse((220, 290, 540, 560), fill=(92, 40, 100))
    d.ellipse((110, -150, 340, 80), fill=(40, 34, 94))
    luz = luz.filter(ImageFilter.GaussianBlur(70))
    from PIL import ImageChops
    return ImageChops.add(img, luz)


def texto(x, y, w, h, contenido, tam, color, nombre, peso="NORMAL", ambiente=False):
    oculto = "" if ambiente else '<Variant mode="AMBIENT" target="alpha" value="0" />'
    return f'''
        <PartText x="{x}" y="{y}" width="{w}" height="{h}" name="{nombre}">
            {oculto}
            <Text align="CENTER">
                <Font family="SYNC_TO_DEVICE" size="{tam}" weight="{peso}" color="{color}">{contenido}</Font>
            </Text>
        </PartText>'''


def dato(expresion, formato):
    return f'<Template>{formato}<Parameter expression="[{expresion}]" /></Template>'


FECHA = ('<Parameter expression="[DAY_OF_WEEK_S]" /><Parameter expression="[DAY]" />'
         '<Parameter expression="[MONTH_S]" />')


def hora(x, y, w, h, tam, color):
    return f'''
        <DigitalClock x="{x}" y="{y}" width="{w}" height="{h}">
            <TimeText format="hh:mm" hourFormat="SYNC_TO_DEVICE" align="CENTER" x="0" y="0" width="{w}" height="{h}">
                <Font family="SYNC_TO_DEVICE" size="{tam}" weight="BOLD" color="{color}" />
            </TimeText>
        </DigitalClock>'''


def escena(fondo, cuerpo):
    return f'''<?xml version="1.0" encoding="utf-8"?>
<WatchFace width="450" height="450">
    <Metadata key="CLOCK_TYPE" value="DIGITAL" />
    <Metadata key="PREVIEW_TIME" value="10:10:00" />
    <Scene backgroundColor="{fondo}">{cuerpo}
    </Scene>
</WatchFace>
'''


def xml_gemini():
    cuerpo = '''
        <PartImage x="0" y="0" width="450" height="450" name="fondo">
            <Variant mode="AMBIENT" target="alpha" value="0" />
            <Image resource="fondo" />
        </PartImage>'''
    cuerpo += segunderos.gemini()
    cuerpo += vida.logo_gemini()
    cuerpo += hora(45, 120, 360, 140, 124, "#FFFFFF")
    cuerpo += vida.linea_xml(75, 250, 300, 40, vida.texto_xml(300, 40, f"<Template>%s %s %s{FECHA}</Template>",
                             "#A8C7FA", 30, "SYNC_TO_DEVICE"), 28, "SYNC_TO_DEVICE")
    cuerpo += texto(52, 292, 114, 38, dato("BATTERY_PERCENT", "%d%%"), 28, "#8AB4F8", "bateria")
    cuerpo += texto(168, 292, 114, 38, dato("HEART_RATE", "♥ %d"), 28, "#F28B9B", "pulso")
    cuerpo += texto(284, 292, 114, 38, dato("STEP_COUNT", "👣 %d"), 28, "#C58AF9", "pasos")
    cuerpo += f'''
        <Group x="120" y="334" width="210" height="84" name="botonApps">
            <Launch target="{APPS}" />
            <Variant mode="AMBIENT" target="alpha" value="0" />
            <PartDraw x="0" y="0" width="210" height="84">
                <RoundRectangle x="20" y="8" width="170" height="60" cornerRadiusX="30" cornerRadiusY="30">
                    <Fill color="#1E1F2E" />
                    <Stroke color="#9B72CB" thickness="3" />
                </RoundRectangle>
            </PartDraw>
            <PartImage x="44" y="24" width="28" height="28"><Image resource="destello" /></PartImage>
            <PartText x="74" y="18" width="100" height="40">
                <Text align="CENTER"><Font family="SYNC_TO_DEVICE" size="30" color="#FFFFFF">Apps</Font></Text>
            </PartText>
        </Group>'''
    return escena("#08090F", cuerpo)


def xml_chatgpt():
    cuerpo = segunderos.chatgpt()
    cuerpo += vida.logo_chatgpt()
    cuerpo += hora(45, 118, 360, 136, 120, "#FFFFFF")
    cuerpo += vida.linea_xml(55, 246, 340, 40, vida.texto_xml(340, 40, f"<Template>Hoy es %s %s %s{FECHA}</Template>",
                             "#B4B4B4", 28, "SYNC_TO_DEVICE"), 28, "SYNC_TO_DEVICE")
    cuerpo += texto(52, 288, 114, 38, dato("BATTERY_PERCENT", "%d%%"), 28, "#19C99C", "bateria")
    cuerpo += texto(168, 288, 114, 38, dato("HEART_RATE", "♥ %d"), 28, "#B4B4B4", "pulso")
    cuerpo += texto(284, 288, 114, 38, dato("STEP_COUNT", "👣 %d"), 28, "#B4B4B4", "pasos")
    # Caja de escribir con boton de enviar: abre las apps
    cuerpo += f'''
        <Group x="95" y="332" width="260" height="86" name="botonApps">
            <Launch target="{APPS}" />
            <Variant mode="AMBIENT" target="alpha" value="0" />
            <PartDraw x="0" y="0" width="260" height="86">
                <RoundRectangle x="14" y="8" width="232" height="62" cornerRadiusX="31" cornerRadiusY="31">
                    <Fill color="#303030" />
                </RoundRectangle>
                <Ellipse x="188" y="15" width="48" height="48"><Fill color="#FFFFFF" /></Ellipse>
                <Line startX="212" startY="51" endX="212" endY="28"><Stroke color="#212121" thickness="5" cap="ROUND" /></Line>
                <Line startX="212" startY="28" endX="202" endY="38"><Stroke color="#212121" thickness="5" cap="ROUND" /></Line>
                <Line startX="212" startY="28" endX="222" endY="38"><Stroke color="#212121" thickness="5" cap="ROUND" /></Line>
            </PartDraw>
            <PartText x="30" y="20" width="150" height="40">
                <Text align="CENTER"><Font family="SYNC_TO_DEVICE" size="28" color="#B4B4B4">Abrir apps</Font></Text>
            </PartText>
        </Group>'''
    return escena("#212121", cuerpo)


def proyecto(carpeta, paquete, etiqueta, xml, imagenes):
    destino = RAIZ / carpeta
    for sub in ("res/raw", "res/xml", "res/drawable-nodpi"):
        (destino / sub).mkdir(parents=True, exist_ok=True)
    manifiesto = (BASE / "AndroidManifest.xml").read_text(encoding="utf-8")
    manifiesto = manifiesto.replace('package="mx.local.caratula"', f'package="{paquete}"')
    manifiesto = manifiesto.replace('android:label="Neon Esfera"', f'android:label="{etiqueta}"')
    (destino / "AndroidManifest.xml").write_text(manifiesto, encoding="utf-8")
    shutil.copy(BASE / "compilar.ps1", destino / "compilar.ps1")
    shutil.copy(BASE / "res/xml/watch_face_info.xml", destino / "res/xml/watch_face_info.xml")
    # Miniatura provisional; se reemplaza con una captura del reloj
    miniatura = destino / "res/drawable-nodpi/preview.png"
    if not miniatura.exists():
        shutil.copy(BASE / "res/drawable-nodpi/preview.png", miniatura)
    (destino / "res/raw/watchface.xml").write_text(xml, encoding="utf-8")
    for nombre, imagen in imagenes.items():
        imagen.save(destino / "res/drawable-nodpi" / f"{nombre}.png")


proyecto("caratula-gemini", "mx.local.caratulagemini", "Gemini", xml_gemini(),
         {"fondo": fondo_gemini(), "destello": destello(88)})
proyecto("caratula-chatgpt", "mx.local.caratulagpt", "ChatGPT", xml_chatgpt(),
         {"logo": Image.open(RAIZ / "logo_chatgpt.png")})
import tocables  # bateria, pulso y pasos tocables

tocables.aplicar(["caratula-gemini", "caratula-chatgpt"])
vida.escena_chatgpt(RAIZ / "caratula-chatgpt/res/drawable-nodpi")
vida.escena_gemini(RAIZ / "caratula-gemini/res/drawable-nodpi", destello(176))
print("listo")

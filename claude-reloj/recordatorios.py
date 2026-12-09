"""Entiende "recuerdame ... a las 5" sin preguntar a nadie. El recordatorio lo guarda el reloj."""
import re
from datetime import datetime, timedelta

NUMEROS = {"una": 1, "un": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7, "ocho": 8,
           "nueve": 9, "diez": 10, "once": 11, "doce": 12, "quince": 15, "veinte": 20, "treinta": 30,
           "cuarenta": 40, "cuarenta y cinco": 45}
N = r"(\d{1,3}|cuarenta y cinco|" + "|".join(k for k in NUMEROS if " " not in k) + r")"
PIDE = r"\b(?:recuerdame|recuerda ?me|acuerdame|recordarme|ponme un recordatorio|hazme acordar)\b"
EN_RATO = (r"\b(?:en|dentro de) (?:(media) hora|" + N + r" ?(minutos?|min\b|horas?)( y media)?)")
A_LAS = (r"\ba (?:las?) " + N + r"(?:(?::|\.| con | y )(\d{2}|media|cuarto))?"
         r"(?: ?(?:horas?\b))?(?: ?(de la manana|de la tarde|de la noche|del dia|a\.? ?m\.?|p\.? ?m\.?))?")
MEDIODIA = r"\b(?:al|a) medio ?dia\b"
MANANA = r"(?<!de la )\bmanana\b"


def plano(texto):
    """Sin acentos ni mayusculas, con el mismo largo (para recortar el original)."""
    return texto.lower().translate(str.maketrans("áéíóúüñ", "aeiouun"))


def numero(s):
    return int(s) if s.isdigit() else NUMEROS[s]


def hora_bonita(cuando, ahora):
    h = cuando.strftime("%I:%M").lstrip("0") + (" am" if cuando.hour < 12 else " pm")
    if cuando.date() != ahora.date():
        return "mañana a las " + h
    return "a las " + h


def entender(texto, ahora=None):
    """None si no es un recordatorio. Si lo es: {"respuesta", y "recordatorio" o "borrar"}."""
    ahora = ahora or datetime.now()
    texto = texto.strip()
    p = plano(texto)
    if re.search(r"\b(borra|borrar|cancela|cancelar|quita|quitar)\b.*\brecordatorios?\b", p):
        return {"respuesta": "Listo, borré tus recordatorios.", "borrar": True}
    pide = re.search(PIDE, p)
    if not pide:
        return None

    quitar = [pide.span()]
    cuando = None
    rato = re.search(EN_RATO, p)
    reloj = re.search(A_LAS, p)
    mediodia = re.search(MEDIODIA, p)
    dia = re.search(MANANA, p)
    if rato:
        quitar.append(rato.span())
        if rato.group(1):
            minutos = 30
        else:
            minutos = numero(rato.group(2))
            if rato.group(3).startswith("h"):
                minutos = minutos * 60 + (30 if rato.group(4) else 0)
        cuando = ahora + timedelta(minutes=minutos)
    elif reloj or mediodia:
        if reloj:
            quitar.append(reloj.span())
            h = numero(reloj.group(1))
            m = {None: 0, "media": 30, "cuarto": 15}.get(reloj.group(2))
            m = int(reloj.group(2)) if m is None else m
            parte = (reloj.group(3) or "").replace(".", "").replace(" ", "")
        else:
            quitar.append(mediodia.span())
            h, m, parte = 12, 0, "pm"
        if h > 23 or m > 59:
            return {"respuesta": "No entendí la hora. Di por ejemplo: a las 5."}
        base = ahora + timedelta(days=1) if dia else ahora
        if parte in ("pm", "delatarde", "delanoche") and h < 12:
            horas = [h + 12]
        elif parte in ("am", "delamanana"):
            horas = [h % 12]
        elif parte or h > 12 or h == 0:
            horas = [h]
        elif h < 7:
            horas = [h + 12]          # "a las 5" casi siempre es en la tarde
        elif h == 12 or dia:
            horas = [h]
        else:
            horas = [h, h + 12]       # la que siga primero
        opciones = [base.replace(hour=x, minute=m, second=0, microsecond=0) for x in horas]
        futuras = [o for o in opciones if o > ahora]
        cuando = futuras[0] if futuras else opciones[0] + timedelta(days=1)
    if cuando is None:
        return {"respuesta": "¿A qué hora? Di por ejemplo: recuérdame llamar a las 5."}
    if dia:
        quitar.append(dia.span())

    letras = list(texto)
    for i, j in quitar:
        letras[i:j] = [" "] * (j - i)
    que = " ".join("".join(letras).split())
    que = re.sub(r"^(?:[\W_]*\b(?:que|de|por favor|oye|claude)\b)+", "", que, flags=re.I)
    que = re.sub(r"\b(?:por favor)\b", "", que, flags=re.I).strip(" ,.;:¿?¡!") or "algo pendiente"
    return {"respuesta": f"Va, te recuerdo {que} {hora_bonita(cuando, ahora)}.",
            "recordatorio": {"que": que[:80], "cuando": int(cuando.timestamp() * 1000)}}


if __name__ == "__main__":
    hoy = datetime(2026, 12, 8, 12, 10)
    for frase, esperado in (
            ("Recuérdame cobrarle a Juan a las 5.", "08 17:00"),
            ("recuérdame que llame a mi mamá en 20 minutos", "08 12:30"),
            ("Recuérdame sacar la basura a las 9 de la noche", "08 21:00"),
            ("recuérdame mañana a las 9 pagar la luz", "09 09:00"),
            ("Oye, recuérdame la junta a las cinco y media de la tarde.", "08 17:30"),
            ("recuérdame tomar agua en media hora", "08 12:40"),
            ("recuérdame comer al mediodía", "09 12:00"),
            ("Recuérdame revisar el servidor en una hora y media", "08 13:40"),
            ("recuérdame cerrar caja a las 8:45 p.m.", "08 20:45"),
            ("recuérdame algo importante", None),
            ("¿qué es un recordatorio?", "no")):
        r = entender(frase, hoy)
        if r is None:
            salio = "no"
        elif "recordatorio" in r:
            salio = datetime.fromtimestamp(r["recordatorio"]["cuando"] / 1000).strftime("%d %H:%M")
        else:
            salio = None
        que = (r or {}).get("recordatorio", {}).get("que", "")
        print("ok " if salio == esperado else "MAL", frase, "->", salio, "|", que)

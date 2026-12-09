"""Aviso al telefono cuando Claude Code termina o te necesita (el reloj vibra con el, sin gastar su pila).

Apagado mientras no exista avisos.txt con la direccion a donde mandarlo (un tema de ntfy)."""
import threading
import time
import urllib.request
from pathlib import Path

DESTINO = Path(__file__).parent / "avisos.txt"
LARGA = 2 * 60  # una respuesta rapida no merece vibrar


def cambios(antes, ahora, momento=None):
    """Lo que vale la pena avisar al pasar de un juego de sesiones al siguiente."""
    momento = momento or time.time()
    salida = []
    for nombre, d in ahora.items():
        previo = antes.get(nombre)
        if not previo or previo.get("estado") == d.get("estado"):
            continue
        if d.get("estado") == "esperando":
            salida.append(f"Claude te necesita en {d.get('proyecto', '')}")
        elif d.get("estado") == "listo" and momento - previo.get("inicio", momento) >= LARGA:
            salida.append(f"Claude terminó en {d.get('proyecto', '')}")
    return salida


def _mandar(url, texto):
    try:
        urllib.request.urlopen(urllib.request.Request(url, texto.encode("utf-8"), {"Title": "Claude Code"}),
                               timeout=10).read()
    except OSError:
        pass  # sin internet un momento: se pierde ese aviso


def avisar(textos):
    if not textos or not DESTINO.exists():
        return
    url = DESTINO.read_text(encoding="utf-8").strip()
    if url.startswith("https://"):
        for texto in textos[:3]:
            threading.Thread(target=_mandar, args=(url, texto), daemon=True).start()


if __name__ == "__main__":
    t = 1000.0
    s = lambda e, inicio=0.0: {"a": {"estado": e, "proyecto": "demo", "inicio": inicio}}
    assert cambios(s("trabajando", t - 300), s("listo"), t) == ["Claude terminó en demo"]
    assert cambios(s("trabajando", t - 20), s("listo"), t) == []          # fue rapido
    assert cambios(s("trabajando"), s("esperando"), t) == ["Claude te necesita en demo"]
    assert cambios(s("esperando"), s("esperando"), t) == []               # ya se aviso
    assert cambios({}, s("listo"), t) == []                               # recien arrancado
    print("avisos ok")

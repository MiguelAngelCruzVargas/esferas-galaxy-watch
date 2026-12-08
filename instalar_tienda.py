"""Instala apps gratuitas desde la Play Store del reloj tocando su boton Instalar.

Uso: python instalar_tienda.py IP:puerto paquete [paquete...]
"""
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ADB = os.path.join(os.environ["LOCALAPPDATA"], r"Android\Sdk\platform-tools\adb.exe")


def adb(serial, *orden):
    r = subprocess.run([ADB, "-s", serial, "shell", *orden], capture_output=True, timeout=60)
    return r.stdout.decode("utf-8", "replace")


def instalado(serial, paquete):
    return f"package:{paquete}" in adb(serial, "pm", "list", "packages", paquete).split()


def pantalla(serial):
    """Textos visibles con el centro de cada uno."""
    adb(serial, "uiautomator", "dump", "/sdcard/ui.xml")
    xml = adb(serial, "cat", "/sdcard/ui.xml")
    nodos = []
    if "<?xml" not in xml:
        return nodos
    for n in ET.fromstring(xml[xml.index("<?xml"):].encode("utf-8")).iter("node"):
        texto = n.get("text") or n.get("content-desc")
        caja = re.findall(r"\d+", n.get("bounds", ""))
        if texto and len(caja) == 4:
            x0, y0, x1, y1 = map(int, caja)
            nodos.append((texto.strip(), (x0 + x1) // 2, (y0 + y1) // 2))
    return nodos


def instalar(serial, paquete):
    if instalado(serial, paquete):
        return "ya estaba"
    adb(serial, "input", "keyevent", "KEYCODE_WAKEUP")
    adb(serial, "am", "start", "-a", "android.intent.action.VIEW", "-d",
        f"market://details?id={paquete}", "com.android.vending")
    time.sleep(7)
    vistos = []
    for _ in range(3):
        nodos = pantalla(serial)
        vistos = [t for t, _, _ in nodos]
        boton = next(((x, y) for t, x, y in nodos if t.lower() == "instalar"), None)
        if boton:
            adb(serial, "input", "tap", str(boton[0]), str(boton[1]))
            for _ in range(30):
                time.sleep(5)
                adb(serial, "input", "keyevent", "KEYCODE_WAKEUP")
                if instalado(serial, paquete):
                    return "instalada"
            return "se toco Instalar, pero aun no termina"
        adb(serial, "input", "swipe", "200", "330", "200", "120", "300")
        time.sleep(2)
    return f"sin boton Instalar; en pantalla: {vistos[:8]}"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    serie = sys.argv[1]
    for pkg in sys.argv[2:]:
        print(f"{pkg}: {instalar(serie, pkg)}", flush=True)

"""Ventana del instalador (tkinter: viene con Python en Windows y Mac; en Linux es el paquete python3-tk).

Todo se dibuja con formas y texto, sin imagenes ni descargas, y se ve igual en Windows, Mac y Linux.
El trabajo de verdad esta en instalar.py; aqui solo se muestra y se piden los datos."""
import math
import queue
import sys
import threading
import traceback

import tkinter as tk
from tkinter import font as tkfont
from tkinter import messagebox

ANCHO, ALTO = 680, 650
ALFABETO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ"   # el mismo de vincular.py: sin 0, O, 1, I, L
FONDO, TARJETA, BORDE, CREMA = "#FAF9F5", "#FFFFFF", "#E6E2D8", "#F3EEE4"
TEXTO, APAGADO = "#1F1E1D", "#6B6A68"
NARANJA, NARANJA_OSC = "#D97757", "#C4623F"
VERDE, ROJO, ROJO_CLARO = "#2E8B63", "#B3402A", "#FBEDE9"
GRIS, GRIS_TEXTO = "#DAD6CB", "#9A9890"


def icono_app(lado):
    """Icono de la ventana: un reloj blanco sobre cuadro naranja, dibujado pixel por pixel (sin archivos)."""
    img = tk.PhotoImage(width=lado, height=lado)
    hexa = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    naranja, claro, oscuro = hexa(NARANJA), hexa("#F7D9CC"), hexa(NARANJA_OSC)

    def caja(u, v, x0, y0, x1, y1, r):   # rectangulo redondeado en coordenadas 0..1
        dx = max(abs(u - (x0 + x1) / 2) - ((x1 - x0) / 2 - r), 0)
        dy = max(abs(v - (y0 + y1) / 2) - ((y1 - y0) / 2 - r), 0)
        return math.hypot(dx, dy) <= r

    def raya(u, v, x0, y0, x1, y1, g):   # segmento con grosor g
        t = max(0.0, min(1.0, ((u - x0) * (x1 - x0) + (v - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2)))
        return math.hypot(u - (x0 + t * (x1 - x0)), v - (y0 + t * (y1 - y0))) <= g / 2

    def punto(u, v):
        if not caja(u, v, 0, 0, 1, 1, 0.22):
            return None
        if caja(u, v, 0.38, 0.08, 0.62, 0.92, 0.04) and not caja(u, v, 0.22, 0.26, 0.78, 0.74, 0.10):
            return claro                                   # correa
        if caja(u, v, 0.22, 0.26, 0.78, 0.74, 0.10):
            if caja(u, v, 0.29, 0.33, 0.71, 0.67, 0.06):
                if raya(u, v, 0.5, 0.5, 0.5, 0.39, 0.06) or raya(u, v, 0.5, 0.5, 0.60, 0.57, 0.06):
                    return (255, 255, 255)                 # manecillas
                return oscuro                              # carátula
            return (255, 255, 255)                         # caja del reloj
        return naranja

    for y in range(lado):
        for x in range(lado):
            muestras = [punto((x + (a + 0.5) / 3) / lado, (y + (b + 0.5) / 3) / lado) for a in range(3) for b in range(3)]
            dentro = [m for m in muestras if m]
            if len(dentro) < 5:      # casi todo fuera del cuadro: transparente
                continue
            r, g, b = (sum(m[k] for m in dentro) // len(dentro) for k in range(3))
            img.put(f"#{r:02x}{g:02x}{b:02x}", (x, y))
    return img


class SinPantalla(Exception):
    pass


class Letras:
    """Tipografias: las propias de cada sistema, para que no se vea ajeno."""

    def __init__(self):
        familias = set(tkfont.families())
        if sys.platform == "win32":
            self.base, self.mono = "Segoe UI", "Consolas"
        elif sys.platform == "darwin":
            self.base, self.mono = "Helvetica Neue", "Menlo"
        else:
            self.base = next((f for f in ("Cantarell", "Ubuntu", "Noto Sans", "DejaVu Sans") if f in familias),
                             tkfont.nametofont("TkDefaultFont").actual("family"))
            self.mono = next((f for f in ("DejaVu Sans Mono", "Ubuntu Mono", "Liberation Mono") if f in familias),
                             "Courier")

    def __call__(self, tam, negrita=False, mono=False):
        return (self.mono if mono else self.base, tam, "bold" if negrita else "normal")


class Boton(tk.Label):
    """Boton plano. Es un Label para que el color se vea igual en los tres sistemas."""

    def __init__(self, padre, texto, comando, letras, primario=True, peligro=False):
        self.comando, self.activo = comando, True
        if primario:
            self.col = (ROJO if peligro else NARANJA, "#962F1D" if peligro else NARANJA_OSC, "white")
        else:
            self.col = (TARJETA, CREMA, TEXTO)
        super().__init__(padre, text=texto, bg=self.col[0], fg=self.col[2], font=letras(12, True),
                         padx=26, pady=11, cursor="hand2", highlightthickness=0 if primario else 1,
                         highlightbackground=BORDE)
        self.bind("<Enter>", lambda _e: self.activo and self.config(bg=self.col[1]))
        self.bind("<Leave>", lambda _e: self.activo and self.config(bg=self.col[0]))
        self.bind("<ButtonRelease-1>", self._soltar)

    def _soltar(self, evento):
        if self.activo and 0 <= evento.x < self.winfo_width() and 0 <= evento.y < self.winfo_height():
            self.comando()

    def habilitar(self, si):
        self.activo = si
        self.config(bg=self.col[0] if si else GRIS, fg=self.col[2] if si else GRIS_TEXTO,
                    cursor="hand2" if si else "arrow")


class Icono(tk.Canvas):
    """Circulito de estado de cada paso: espera, trabajando (gira), listo o fallo."""

    def __init__(self, padre):
        super().__init__(padre, width=26, height=26, bg=TARJETA, highlightthickness=0)
        self.estado, self.angulo = "espera", 0
        self.dibujar()

    def poner(self, estado):
        self.estado = estado
        self.dibujar()

    def dibujar(self):
        self.delete("all")
        if self.estado == "espera":
            self.create_oval(4, 4, 22, 22, outline=GRIS, width=2)
        elif self.estado == "trabaja":
            self.create_oval(4, 4, 22, 22, outline=CREMA, width=3)
            self.create_arc(4, 4, 22, 22, start=self.angulo, extent=100, style="arc", outline=NARANJA, width=3)
        elif self.estado == "listo":
            self.create_oval(3, 3, 23, 23, fill=VERDE, outline=VERDE)
            self.create_line(8, 13, 12, 17, 19, 9, fill="white", width=3, capstyle="round", joinstyle="round")
        else:
            self.create_oval(3, 3, 23, 23, fill=ROJO, outline=ROJO)
            self.create_line(9, 9, 17, 17, fill="white", width=3, capstyle="round")
            self.create_line(17, 9, 9, 17, fill="white", width=3, capstyle="round")

    def girar(self):
        if self.estado == "trabaja":
            self.angulo = (self.angulo - 28) % 360
            self.dibujar()


class Interruptor(tk.Frame):
    """Casilla con titulo y explicacion; todo el renglon se puede tocar."""

    def __init__(self, padre, titulo, detalle, letras):
        super().__init__(padre, bg=TARJETA, cursor="hand2", highlightthickness=1, highlightbackground=BORDE)
        self.valor = False
        self.caja = tk.Canvas(self, width=26, height=26, bg=TARJETA, highlightthickness=0)
        self.caja.grid(row=0, column=0, rowspan=2, padx=(14, 12), pady=12, sticky="n")
        t = tk.Label(self, text=titulo, bg=TARJETA, fg=TEXTO, font=letras(11, True), anchor="w", justify="left")
        d = tk.Label(self, text=detalle, bg=TARJETA, fg=APAGADO, font=letras(10), anchor="w", justify="left",
                     wraplength=520)
        t.grid(row=0, column=1, sticky="w", pady=(11, 0))
        d.grid(row=1, column=1, sticky="w", pady=(0, 11), padx=(0, 12))
        for w in (self, self.caja, t, d):
            w.bind("<ButtonRelease-1>", self.cambiar)
        self.dibujar()

    def cambiar(self, _e=None):
        self.valor = not self.valor
        self.dibujar()

    def dibujar(self):
        self.caja.delete("all")
        if self.valor:
            self.caja.create_rectangle(2, 2, 24, 24, fill=NARANJA, outline=NARANJA)
            self.caja.create_line(7, 13, 11, 18, 19, 8, fill="white", width=3, capstyle="round", joinstyle="round")
        else:
            self.caja.create_rectangle(2, 2, 24, 24, fill=TARJETA, outline=GRIS, width=2)


class App:
    def __init__(self, nucleo, a, casa, destino):
        self.n, self.a, self.casa, self.destino = nucleo, a, casa, destino
        try:
            self.raiz = tk.Tk()
        except tk.TclError as e:
            raise SinPantalla(e)
        self.L = Letras()
        self.cola = queue.Queue()
        self.iconos = {}
        self.pagina = None
        self.paso_actual = None
        self.pasos = []
        self.activa = True
        self._inicio_quitar = bool(a.quitar)
        r = self.raiz
        r.title("Reloj Claude")
        try:   # que no salga la pluma de Tk / el icono de Python
            self.iconos_ventana = [icono_app(n) for n in (64, 32)]
            r.iconphoto(True, *self.iconos_ventana)
        except tk.TclError:
            pass
        r.configure(bg=FONDO)
        r.resizable(False, False)
        self.compacto = r.winfo_screenheight() < ALTO + 140   # pantalla chica: cabecera sin dibujo
        alto = ALTO - 88 if self.compacto else ALTO
        r.geometry(f"{ANCHO}x{alto}+{(r.winfo_screenwidth() - ANCHO) // 2}+{max(10, (r.winfo_screenheight() - alto) // 3)}")
        r.report_callback_exception = self.error_inesperado
        r.protocol("WM_DELETE_WINDOW", self.cerrar)
        self.servidor_fijo = a.servidor or self.leer_servidor_empacado()
        self.cabecera()
        self.barra_pasos()
        self.cuerpo = tk.Frame(r, bg=FONDO)
        self.cuerpo.pack(fill="both", expand=True, padx=36, pady=(2, 18))
        self.paginas = {}
        self.armar_formulario()
        self.armar_progreso()
        self.armar_listo()
        self.armar_quitar()
        self.mostrar("quitar" if a.quitar else "formulario")
        self.animar()
        r.after(150, self.revisar_cola)
        r.lift()
        r.attributes("-topmost", True)
        r.after(400, lambda: r.attributes("-topmost", False))

    # ------------------------------------------------------------ piezas comunes
    def leer_servidor_empacado(self):
        ruta = self.n.AQUI / "servidor.txt"
        return ruta.read_text(encoding="utf-8").strip() if ruta.exists() else ""

    def cabecera(self):
        compacto = self.compacto
        c = tk.Canvas(self.raiz, width=ANCHO, height=62 if compacto else 150, bg=NARANJA, highlightthickness=0)
        c.pack()
        self.cab, self.puntos, self.fase = c, [], 0
        if compacto:  # pantalla chica: solo el titulo
            c.create_text(ANCHO // 2, 31, text="Reloj Claude", fill="white", font=self.L(20, True))
            return
        o = -22  # todo el dibujo sube para que la ventana quepa en pantallas chicas
        # laptop
        c.create_rectangle(190, 36 + o, 262, 86 + o, fill="white", outline="white")
        c.create_rectangle(196, 42 + o, 256, 80 + o, fill=NARANJA_OSC, outline=NARANJA_OSC)
        # el simbolo de una terminal: >_
        c.create_line(211, 49 + o, 224, 61 + o, 211, 73 + o, fill="white", width=4, capstyle="round", joinstyle="round")
        c.create_line(230, 73 + o, 244, 73 + o, fill="white", width=4, capstyle="round")
        c.create_polygon(178, 92 + o, 274, 92 + o, 268, 100 + o, 184, 100 + o, fill="white", outline="white")
        # reloj
        c.create_rectangle(436, 30 + o, 462, 52 + o, fill="#F2C3B1", outline="#F2C3B1")
        c.create_rectangle(436, 76 + o, 462, 98 + o, fill="#F2C3B1", outline="#F2C3B1")
        c.create_rectangle(422, 46 + o, 476, 84 + o, fill="white", outline="white")
        c.create_rectangle(427, 51 + o, 471, 79 + o, fill=NARANJA_OSC, outline=NARANJA_OSC)
        c.create_line(449, 57 + o, 449, 66 + o, 456, 70 + o, fill="white", width=3, capstyle="round", joinstyle="round")
        # camino entre los dos
        self.camino_y = 66 + o
        c.create_line(284, self.camino_y, 410, self.camino_y, fill="#F2C3B1", width=3, dash=(2, 7), capstyle="round")
        self.puntos = [c.create_oval(0, 0, 0, 0, fill="white", outline="white") for _ in range(3)]
        c.create_text(ANCHO // 2, 104, text="Reloj Claude", fill="white", font=self.L(24, True))
        c.create_text(ANCHO // 2, 131, text="Conecta Claude Code de esta computadora con tu reloj",
                      fill="#FBE3DA", font=self.L(11))

    def barra_pasos(self):
        self.barra = tk.Canvas(self.raiz, width=ANCHO, height=62, bg=FONDO, highlightthickness=0)
        self.barra.pack()
        self.marcar_paso(1)

    def marcar_paso(self, actual, quitando=False):
        b = self.barra
        b.delete("all")
        nombres = ["Código", "Instalar", "Listo"] if not quitando else ["Confirmar", "Quitar", "Listo"]
        x0, sep = 150, 190
        for i, nombre in enumerate(nombres, 1):
            x = x0 + (i - 1) * sep
            hecho, ahora = i < actual, i == actual
            if i > 1:
                b.create_line(x - sep + 16, 24, x - 16, 24, fill=VERDE if hecho or ahora else GRIS, width=2)
            b.create_oval(x - 14, 10, x + 14, 38, fill=VERDE if hecho else (NARANJA if ahora else FONDO),
                          outline=VERDE if hecho else (NARANJA if ahora else GRIS), width=2)
            if hecho:
                b.create_line(x - 6, 24, x - 2, 28, x + 6, 19, fill="white", width=3, capstyle="round", joinstyle="round")
            else:
                b.create_text(x, 24, text=str(i), fill="white" if ahora else GRIS_TEXTO, font=self.L(11, True))
            b.create_text(x, 50, text=nombre, fill=TEXTO if ahora else APAGADO, font=self.L(10, ahora))

    def titulo(self, padre, texto, sub=None):
        tk.Label(padre, text=texto, bg=FONDO, fg=TEXTO, font=self.L(17, True), anchor="w").pack(fill="x")
        if sub:
            tk.Label(padre, text=sub, bg=FONDO, fg=APAGADO, font=self.L(11), anchor="w", justify="left",
                     wraplength=ANCHO - 72).pack(fill="x", pady=(2, 0))

    def renglon_numerado(self, padre, n, texto):
        f = tk.Frame(padre, bg=FONDO)
        f.pack(fill="x", pady=3)
        c = tk.Canvas(f, width=26, height=26, bg=FONDO, highlightthickness=0)
        c.pack(side="left")
        c.create_oval(1, 1, 25, 25, fill=CREMA, outline=BORDE)
        c.create_text(13, 13, text=str(n), fill=NARANJA_OSC, font=self.L(10, True))
        tk.Label(f, text=texto, bg=FONDO, fg=TEXTO, font=self.L(11), anchor="w", justify="left",
                 wraplength=ANCHO - 120).pack(side="left", padx=10)

    def nueva_pagina(self, nombre):
        f = tk.Frame(self.cuerpo, bg=FONDO)
        self.paginas[nombre] = f
        return f

    def mostrar(self, nombre):
        for f in self.paginas.values():
            f.pack_forget()
        self.paginas[nombre].pack(fill="both", expand=True)
        self.pagina = nombre
        self.marcar_paso({"formulario": 1, "quitar": 1, "progreso": 2, "listo": 3}[nombre], self.a.quitar)

    # ------------------------------------------------------------ pagina 1: codigo
    def armar_formulario(self):
        f = self.nueva_pagina("formulario")
        pie = tk.Frame(f, bg=FONDO)   # el pie se empaca primero: asi nunca queda tapado
        pie.pack(side="bottom", fill="x")
        self.titulo(f, "Escribe el código de tu reloj")
        self.renglon_numerado(f, 1, "En el reloj abre la app Claude.")
        self.renglon_numerado(f, 2, "Toca la mascota de arriba («Vincular una PC»).")
        self.renglon_numerado(f, 3, "Escribe aquí el código de 12 letras. Vale 5 minutos y una sola vez.")

        marco = tk.Frame(f, bg=NARANJA, padx=2, pady=2)
        marco.pack(pady=(10, 2))
        self.codigo = tk.StringVar()
        self.entrada = tk.Entry(marco, textvariable=self.codigo, font=self.L(22, True, True), justify="center",
                                width=16, bd=0, relief="flat", bg=TARJETA, fg=TEXTO, insertbackground=NARANJA,
                                highlightthickness=0)
        self.entrada.pack(ipady=5)
        self.codigo.trace_add("write", self.al_escribir)
        self.pista = tk.Label(f, text="Sin 0, O, 1, I ni L: el reloj no las usa.", bg=FONDO, fg=APAGADO,
                              font=self.L(10))
        self.pista.pack()

        if not self.servidor_fijo:
            fila = tk.Frame(f, bg=FONDO)
            fila.pack(fill="x", pady=(8, 0))
            tk.Label(fila, text="Servidor", bg=FONDO, fg=APAGADO, font=self.L(10, True)).pack(side="left", padx=(0, 10))
            marco2 = tk.Frame(fila, bg=BORDE, padx=1, pady=1)
            marco2.pack(side="left", fill="x", expand=True)
            self.servidor = tk.StringVar()
            e = tk.Entry(marco2, textvariable=self.servidor, font=self.L(12), bd=0, relief="flat", bg=TARJETA,
                         fg=TEXTO, highlightthickness=0)
            e.pack(fill="x", ipady=5, padx=2)
            self.servidor.trace_add("write", lambda *_: self.revisar_formulario())
            tk.Label(f, text="La dirección que sale en el reloj junto al código.", bg=FONDO, fg=APAGADO,
                     font=self.L(9), anchor="w").pack(fill="x")
        else:
            self.servidor = tk.StringVar(value=self.servidor_fijo)

        self.permiso = Interruptor(f, "Que el reloj conteste Sí / No a los permisos de Claude Code",
                                   "Opcional. Lo peligroso (borrar, git push, ssh, claves) nunca se aprueba desde el reloj.", self.L)
        self.permiso.pack(fill="x", pady=(10, 0))

        enlace = tk.Label(pie, text="Quitar de esta PC", bg=FONDO, fg=APAGADO, font=self.L(10), cursor="hand2")
        enlace.pack(side="left", pady=8)
        enlace.bind("<ButtonRelease-1>", lambda _e: self.ir_a_quitar())
        self.conectar = Boton(pie, "Conectar e instalar", self.empezar, self.L)
        self.conectar.pack(side="right")
        self.conectar.habilitar(False)
        self.entrada.focus_set()
        self.raiz.bind("<Return>", lambda _e: self.conectar.activo and self.pagina == "formulario" and self.empezar())

    def al_escribir(self, *_):
        limpio = "".join(c for c in self.codigo.get().upper() if c in ALFABETO)[:12]
        formato = "-".join(limpio[i:i + 4] for i in range(0, len(limpio), 4))
        if formato != self.codigo.get():
            self.codigo.set(formato)
            self.entrada.icursor("end")
        self.revisar_formulario()

    def revisar_formulario(self):
        completo = len([c for c in self.codigo.get() if c in ALFABETO]) == 12
        self.conectar.habilitar(completo and bool(self.servidor.get().strip()))
        if completo:
            self.pista.config(text="Código completo. Pulsa «Conectar e instalar».", fg=VERDE)
        else:
            self.pista.config(text="Sin 0, O, 1, I ni L: el reloj no las usa.", fg=APAGADO)

    # ------------------------------------------------------------ pagina 2: progreso
    def armar_progreso(self):
        f = self.nueva_pagina("progreso")
        self.pie_progreso = tk.Frame(f, bg=FONDO)
        self.pie_progreso.pack(side="bottom", fill="x")
        self.titulo_progreso = tk.Label(f, text="", bg=FONDO, fg=TEXTO, font=self.L(17, True), anchor="w")
        self.titulo_progreso.pack(fill="x")
        self.sub_progreso = tk.Label(f, text="", bg=FONDO, fg=APAGADO, font=self.L(11), anchor="w")
        self.sub_progreso.pack(fill="x", pady=(2, 10))
        self.lista = tk.Frame(f, bg=TARJETA, highlightthickness=1, highlightbackground=BORDE)
        self.lista.pack(fill="x")
        self.barra_avance = tk.Canvas(f, height=10, bg=FONDO, highlightthickness=0)
        self.barra_avance.pack(fill="x", pady=(14, 0))
        self.barra_avance.bind("<Configure>", lambda _e: self.dibujar_avance())
        self.avance = 0.0
        self.caja_error = tk.Frame(f, bg=ROJO_CLARO, highlightthickness=1, highlightbackground="#E8B7AB")
        self.texto_error = tk.Label(self.caja_error, text="", bg=ROJO_CLARO, fg=ROJO, font=self.L(11),
                                    justify="left", anchor="w", wraplength=ANCHO - 120)
        self.texto_error.pack(fill="x", padx=14, pady=10)
        self.volver = Boton(self.pie_progreso, "Volver a intentar", self.volver_al_formulario, self.L, primario=False)

    def preparar_progreso(self, titulo, sub, pasos):
        self.titulo_progreso.config(text=titulo)
        self.sub_progreso.config(text=sub)
        for w in self.lista.winfo_children():
            w.destroy()
        self.iconos, self.pasos, self.paso_actual = {}, [c for c, _ in pasos], None
        for i, (clave, texto) in enumerate(pasos):
            fila = tk.Frame(self.lista, bg=TARJETA)
            fila.pack(fill="x", padx=14, pady=(9 if i == 0 else 2, 9 if i == len(pasos) - 1 else 2))
            ic = Icono(fila)
            ic.pack(side="left")
            tk.Label(fila, text=texto, bg=TARJETA, fg=TEXTO, font=self.L(11), anchor="w").pack(side="left", padx=12)
            self.iconos[clave] = ic
        self.caja_error.pack_forget()
        self.volver.pack_forget()
        self.barra_avance.pack(fill="x", pady=(14, 0))
        self.avance = 0.0
        self.dibujar_avance()

    def dibujar_avance(self):
        c = self.barra_avance
        c.delete("all")
        w = max(c.winfo_width(), 10)
        c.create_rectangle(0, 0, w, 10, fill=CREMA, outline="")
        c.create_rectangle(0, 0, int(w * self.avance), 10, fill=VERDE if self.avance >= 1 else NARANJA, outline="")

    def al_paso(self, clave):
        """Se llama desde el hilo de trabajo: solo deja el aviso en la cola."""
        self.cola.put(("paso", clave))

    def pintar_paso(self, clave):
        if self.paso_actual in self.iconos:
            self.iconos[self.paso_actual].poner("listo")
        self.paso_actual = clave
        self.iconos[clave].poner("trabaja")
        self.avance = self.pasos.index(clave) / len(self.pasos)
        self.dibujar_avance()

    # ------------------------------------------------------------ pagina 3: listo
    def armar_listo(self):
        f = self.nueva_pagina("listo")
        pie = tk.Frame(f, bg=FONDO)
        pie.pack(side="bottom", fill="x")
        self.gran = tk.Canvas(f, width=84, height=84, bg=FONDO, highlightthickness=0)
        self.gran.pack(pady=(6, 4))
        self.gran.create_oval(4, 4, 80, 80, fill=VERDE, outline=VERDE)
        self.gran.create_line(24, 43, 37, 56, 60, 29, fill="white", width=7, capstyle="round", joinstyle="round")
        self.titulo_listo = tk.Label(f, text="", bg=FONDO, fg=TEXTO, font=self.L(19, True))
        self.titulo_listo.pack()
        self.sub_listo = tk.Label(f, text="", bg=FONDO, fg=APAGADO, font=self.L(11), wraplength=ANCHO - 100,
                                  justify="center")
        self.sub_listo.pack(pady=(2, 10))
        self.siguientes = tk.Frame(f, bg=FONDO)
        self.siguientes.pack(fill="x")
        self.detalle_listo = tk.Label(f, text="", bg=FONDO, fg=APAGADO, font=self.L(9), justify="left",
                                      anchor="w", wraplength=ANCHO - 72)
        self.detalle_listo.pack(fill="x", pady=(12, 0))
        Boton(pie, "Cerrar", self.cerrar, self.L).pack(side="right")

    def mostrar_listo(self, titulo, sub, siguientes, detalle):
        self.titulo_listo.config(text=titulo)
        self.sub_listo.config(text=sub)
        for w in self.siguientes.winfo_children():
            w.destroy()
        for i, t in enumerate(siguientes, 1):
            self.renglon_numerado(self.siguientes, i, t)
        self.detalle_listo.config(text=detalle)
        self.mostrar("listo")

    # ------------------------------------------------------------ pagina: quitar
    def armar_quitar(self):
        f = self.nueva_pagina("quitar")
        pie = tk.Frame(f, bg=FONDO)
        pie.pack(side="bottom", fill="x")
        self.titulo(f, "Quitar Reloj Claude de esta PC",
                    "Se deshace todo lo que hizo el instalador. Tu reloj y tu servidor no se tocan.")
        caja = tk.Frame(f, bg=TARJETA, highlightthickness=1, highlightbackground=BORDE)
        caja.pack(fill="x", pady=(14, 0))
        for t in ("Se quitan los avisos de Claude Code (tu configuración se respalda antes).",
                  f"Se borra la carpeta del programa y las llaves:\n{self.destino}"):
            tk.Label(caja, text="•  " + t, bg=TARJETA, fg=TEXTO, font=self.L(11), anchor="w", justify="left",
                     wraplength=ANCHO - 120).pack(fill="x", padx=14, pady=7)
        Boton(pie, "Cancelar", self.cancelar_quitar, self.L, primario=False).pack(side="left")
        Boton(pie, "Quitar", self.empezar_quitar, self.L, peligro=True).pack(side="right")

    def ir_a_quitar(self):
        self.a.quitar = True
        self.mostrar("quitar")

    def cancelar_quitar(self):
        if self.a_quitar_desde_inicio:
            self.cerrar()
        else:
            self.a.quitar = False
            self.mostrar("formulario")

    @property
    def a_quitar_desde_inicio(self):
        return getattr(self, "_inicio_quitar", False)

    # ------------------------------------------------------------ acciones
    def empezar(self):
        servidor, codigo = self.servidor.get().strip(), self.codigo.get()
        permiso = "si" if self.permiso.valor else "no"
        self.preparar_progreso("Conectando tu PC con tu reloj…", "No cierres esta ventana, tarda unos segundos.",
                               self.n.PASOS)
        self.mostrar("progreso")
        usar_entorno = not self.a.prueba
        self.trabajo(lambda: self.n.instalar(servidor, codigo, permiso, self.casa, self.destino, usar_entorno,
                                             self.al_paso, lambda _t: None), "instalar")

    def empezar_quitar(self):
        self.preparar_progreso("Quitando Reloj Claude…", "Un momento.", self.n.PASOS_QUITAR)
        self.mostrar("progreso")
        usar_entorno = not self.a.prueba
        self.trabajo(lambda: self.n.quitar(self.casa, self.destino, usar_entorno, self.al_paso, lambda _t: None),
                     "quitar")

    def trabajo(self, tarea, que):
        def correr():
            try:
                self.cola.put(("fin", que, tarea()))
            except self.n.Fallo as e:
                self.cola.put(("fallo", que, str(e)))
            except Exception:  # un error de programa: se muestra completo para poder arreglarlo
                self.cola.put(("fallo", que, "Algo falló por dentro:\n" + traceback.format_exc(limit=3)))
        threading.Thread(target=correr, daemon=True).start()

    def revisar_cola(self):
        try:
            while True:
                m = self.cola.get_nowait()
                if m[0] == "paso":
                    self.pintar_paso(m[1])
                elif m[0] == "fin":
                    self.terminar(m[1], m[2])
                else:
                    self.fallar(m[2])
        except queue.Empty:
            pass
        if self.activa:
            self.raiz.after(100, self.revisar_cola)

    def terminar(self, que, r):
        for ic in self.iconos.values():
            ic.poner("listo")
        self.avance = 1.0
        self.dibujar_avance()
        self.raiz.update_idletasks()
        if que == "instalar":
            sub = "Claude Code ya manda sus avisos a tu reloj."
            if r["avisos"]:
                sub += "\n" + r["avisos"][0]
            siguientes = ["Abre una sesión NUEVA de Claude Code (las que ya estaban abiertas no lo ven).",
                          "En el reloj toca «Avísame» para recibir los avisos."]
            if r["permiso"]:
                siguientes.append("Cuando Claude pida un permiso, te saldrá Sí / No en el reloj.")
            donde = "\n".join(str(c) for c in r["configuradas"])
            self.mostrar_listo("¡Listo, tu PC está conectada!", sub, siguientes,
                               f"Programa: {r['destino']}\nAvisos puestos en:\n{donde}\n(Al lado de cada archivo hay una copia de respaldo.)")
        else:
            self.mostrar_listo("Quitado", "Esta PC ya no manda avisos a tu reloj.",
                               ["Las sesiones de Claude Code que ya estaban abiertas dejan de avisar al cerrarlas."],
                               "" if r["borrada"] else f"Algo sigue en uso. Reinicia y borra a mano:\n{self.destino}")

    def fallar(self, mensaje):
        if self.paso_actual in self.iconos:
            self.iconos[self.paso_actual].poner("fallo")
        self.texto_error.config(text=mensaje)
        self.barra_avance.pack_forget()   # el espacio se usa para el mensaje
        self.caja_error.pack(fill="x", pady=(12, 0))
        self.volver.pack(side="right", pady=(8, 0))
        self.titulo_progreso.config(text="No se pudo terminar")
        self.sub_progreso.config(text="Lee el mensaje de abajo y vuelve a intentar.")

    def volver_al_formulario(self):
        self.mostrar("quitar" if self.a.quitar else "formulario")

    def animar(self):
        if not self.activa:
            return
        for ic in self.iconos.values():
            ic.girar()
        self.fase = (self.fase + 1) % 30
        for i, p in enumerate(self.puntos):
            t = ((self.fase / 30) + i / len(self.puntos)) % 1
            x, y = 290 + 114 * t, self.camino_y
            r = 4
            self.cab.coords(p, x - r, y - r, x + r, y + r)
        self.raiz.after(50, self.animar)

    def error_inesperado(self, tipo, valor, tb):
        messagebox.showerror("Reloj Claude", "Algo falló por dentro:\n\n" + "".join(traceback.format_exception(tipo, valor, tb)[-3:]))

    def cerrar(self):
        self.activa = False
        self.raiz.destroy()


def lanzar(nucleo, a, casa, destino):
    app = App(nucleo, a, casa, destino)
    app.raiz.mainloop()
    return 0

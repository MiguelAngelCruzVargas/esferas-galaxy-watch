package mx.local.esfera;

import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RectF;
import android.graphics.drawable.Drawable;
import android.view.HapticFeedbackConstants;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.VelocityTracker;
import android.view.View;
import android.view.ViewConfiguration;

import java.util.ArrayList;
import java.util.List;

/**
 * Panal de iconos proyectado sobre una esfera. No tiene orillas: las apps se repiten
 * en mosaico, asi que se puede girar sin fin en cualquier direccion.
 */
public class SphereView extends View {

    static class App {
        final String nombre;
        final Drawable icono;
        final Intent abrir;
        Bitmap imagen;

        App(String nombre, Drawable icono, Intent abrir) {
            this.nombre = nombre;
            this.icono = icono;
            this.abrir = abrir;
        }
    }

    /** Un icono ya dibujado en pantalla, para saber cual se toco. */
    private static class Visible {
        final App app;
        final float x, y, radio;

        Visible(App app, float x, float y, float radio) {
            this.app = app;
            this.x = x;
            this.y = y;
            this.radio = radio;
        }
    }

    private static final int LADO_ICONO = 144;
    private static final float ALTO_FILA = 0.866f;

    private final List<App> apps = new ArrayList<>();
    private final List<Visible> visibles = new ArrayList<>();
    private final Paint pintura = new Paint(Paint.ANTI_ALIAS_FLAG | Paint.FILTER_BITMAP_FLAG);
    private final Paint texto = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint marca = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF destino = new RectF();
    private final Path curva = new Path();
    private final int margenToque;

    private float centroX, centroY, paso, radioEsfera, radioIcono;
    private int salto = 1;            // cuantas apps se avanza al bajar una fila
    private App[] mosaico = {};       // que app va en cada residuo del mosaico
    private float despX, despY;       // cuanto se ha arrastrado el panal
    private float metaX, metaY;       // desplazamiento que deja un icono al centro
    private float velX, velY;         // inercia en px/s
    private float ultimoX, ultimoY, inicioX, inicioY;
    private boolean tocando, arrastrando;
    private long ultimoCuadro;
    private VelocityTracker rastreador;
    private App centrada;
    boolean sinHora;                  // al tomar la foto, para no congelar una hora vieja

    public SphereView(Context contexto) {
        super(contexto);
        margenToque = ViewConfiguration.get(contexto).getScaledTouchSlop();
        texto.setColor(Color.WHITE);
        texto.setTextAlign(Paint.Align.CENTER);
        texto.setShadowLayer(6f, 0f, 0f, Color.BLACK);
        setFocusable(true);
        setFocusableInTouchMode(true);
    }

    void setApps(List<App> nuevas) {
        apps.clear();
        apps.addAll(nuevas);
        for (App a : apps) a.imagen = redondear(a.icono);
        salto = mejorSalto(apps.size());
        mosaico = repartir(apps, salto);
        despX = despY = velX = velY = 0;
        invalidate();
    }

    /**
     * Elige el salto entre filas que separa lo mas posible las copias de una misma app,
     * para que en pantalla se vean repetidas lo menos posible.
     */
    private static int mejorSalto(int n) {
        int mejor = 1, mejorDistancia = -1;
        for (int s = 1; s < n; s++) {
            int minima = Integer.MAX_VALUE;
            for (int r = -n; r <= n; r++) {
                for (int q = -n; q <= n; q++) {
                    if ((q == 0 && r == 0) || Math.floorMod(q + r * s, n) != 0) continue;
                    minima = Math.min(minima, q * q + q * r + r * r);
                }
            }
            if (minima > mejorDistancia) {
                mejorDistancia = minima;
                mejor = s;
            }
        }
        return mejor;
    }

    /** Las primeras apps de la lista quedan en las celdas mas cercanas al centro inicial. */
    private static App[] repartir(List<App> apps, int salto) {
        int n = apps.size();
        int[] distancia = new int[n];
        java.util.Arrays.fill(distancia, Integer.MAX_VALUE);
        for (int r = -n; r <= n; r++) {
            for (int q = -n; q <= n; q++) {
                int k = Math.floorMod(q + r * salto, n);
                distancia[k] = Math.min(distancia[k], q * q + q * r + r * r);
            }
        }
        List<Integer> residuos = new ArrayList<>();
        for (int k = 0; k < n; k++) residuos.add(k);
        residuos.sort((a, b) -> Integer.compare(distancia[a], distancia[b]));
        App[] salida = new App[n];
        for (int i = 0; i < n; i++) salida[residuos.get(i)] = apps.get(i);
        return salida;
    }

    @Override
    protected void onSizeChanged(int ancho, int alto, int anchoAntes, int altoAntes) {
        centroX = ancho / 2f;
        centroY = alto / 2f;
        float lado = Math.min(ancho, alto);
        paso = lado * 0.285f;
        radioIcono = lado * 0.132f;
        radioEsfera = lado * 0.48f;
        texto.setTextSize(lado * 0.065f);
        // Pide al sistema que no use las orillas para sus propios gestos
        setSystemGestureExclusionRects(java.util.Collections.singletonList(
                new android.graphics.Rect(0, 0, ancho, alto)));
    }

    private static Bitmap redondear(Drawable icono) {
        Bitmap salida = Bitmap.createBitmap(LADO_ICONO, LADO_ICONO, Bitmap.Config.ARGB_8888);
        Canvas lienzo = new Canvas(salida);
        Path circulo = new Path();
        circulo.addCircle(LADO_ICONO / 2f, LADO_ICONO / 2f, LADO_ICONO / 2f, Path.Direction.CW);
        lienzo.clipPath(circulo);
        icono.setBounds(0, 0, LADO_ICONO, LADO_ICONO);
        icono.draw(lienzo);
        return salida;
    }

    @Override
    protected void onDraw(Canvas lienzo) {
        boolean sigue = avanzar();
        lienzo.drawColor(Color.BLACK);
        visibles.clear();
        if (apps.isEmpty() || paso == 0) return;

        // Solo se recorren las celdas que rodean al centro de la pantalla
        int filaCentro = Math.round(-despY / (paso * ALTO_FILA));
        int colCentro = Math.round(-despX / paso - filaCentro / 2f);

        App cercana = null;
        float menor = Float.MAX_VALUE;
        float aroX = 0, aroY = 0, aroRadio = 0;
        for (int r = filaCentro - 4; r <= filaCentro + 4; r++) {
            for (int q = colCentro - 5; q <= colCentro + 5; q++) {
                float mundoX = paso * (q + r / 2f), mundoY = paso * r * ALTO_FILA;
                float x = mundoX + despX, y = mundoY + despY;
                float d = (float) Math.hypot(x, y);
                float angulo = d / radioEsfera;
                if (angulo >= Math.PI / 2) continue;

                // Proyeccion esferica: hacia la orilla los iconos se juntan, se encogen y se apagan
                float profundidad = (float) Math.cos(angulo);
                float proyectada = radioEsfera * (float) Math.sin(angulo);
                float factor = d == 0 ? 0 : proyectada / d;
                float px = centroX + x * factor, py = centroY + y * factor;
                float radio = radioIcono * profundidad;

                App a = mosaico[Math.floorMod(q + r * salto, mosaico.length)];
                pintura.setAlpha((int) (255 * Math.min(1f, 0.25f + profundidad)));
                destino.set(px - radio, py - radio, px + radio, py + radio);
                lienzo.drawBitmap(a.imagen, null, destino, pintura);
                visibles.add(new Visible(a, px, py, radio));

                if (d < menor) {
                    menor = d;
                    cercana = a;
                    metaX = -mundoX;
                    metaY = -mundoY;
                    aroX = px;
                    aroY = py;
                    aroRadio = radio;
                }
            }
        }

        if (cercana != centrada) {
            if (centrada != null && (tocando || sigue)) {
                performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
            }
            centrada = cercana;
        }
        if (centrada != null) {
            dibujarLuz(lienzo, aroX, aroY, aroRadio);
            dibujarNombre(lienzo, centrada.nombre);
        }
        if (!sinHora) dibujarHora(lienzo);
        boolean falta = !tocando && Math.hypot(metaX - despX, metaY - despY) > 0.5;
        if (sigue || falta) postInvalidateOnAnimation();
    }

    /** Aro blanco con resplandor alrededor del icono del centro. */
    private void dibujarLuz(Canvas lienzo, float x, float y, float radio) {
        marca.setStyle(Paint.Style.STROKE);
        // Resplandor: aros cada vez mas anchos y transparentes
        for (int i = 4; i >= 1; i--) {
            marca.setStrokeWidth(5 + i * 4);
            marca.setColor(Color.argb(95 - i * 18, 76, 201, 240));
            lienzo.drawCircle(x, y, radio + 4, marca);
        }
        marca.setStrokeWidth(5);
        marca.setColor(Color.WHITE);
        lienzo.drawCircle(x, y, radio + 4, marca);
    }

    /** Nombre de la app del centro, curvado siguiendo la orilla de la pantalla redonda. */
    private void dibujarNombre(Canvas lienzo, String nombre) {
        float alto = texto.getTextSize();
        float radioTexto = Math.min(getWidth(), getHeight()) / 2f - alto * 0.65f;
        float radioFondo = radioTexto - alto * 0.36f;

        // Si ni curvado cabe, se recorta con puntos suspensivos
        float largoMaximo = (float) (radioFondo * Math.toRadians(140));
        if (texto.measureText(nombre) > largoMaximo) {
            int letras = texto.breakText(nombre, true, largoMaximo - texto.measureText("…"), null);
            nombre = nombre.substring(0, letras).trim() + "…";
        }

        // Fondo: un arco grueso con puntas redondas (primero el borde, luego el relleno)
        float barrido = (float) Math.toDegrees((texto.measureText(nombre) + alto * 0.3f) / radioFondo);
        destino.set(centroX - radioFondo, centroY - radioFondo,
                centroX + radioFondo, centroY + radioFondo);
        marca.setStyle(Paint.Style.STROKE);
        marca.setStrokeCap(Paint.Cap.ROUND);
        marca.setStrokeWidth(alto * 1.4f + 4);
        marca.setColor(Color.rgb(76, 201, 240));
        lienzo.drawArc(destino, 90 - barrido / 2, barrido, false, marca);
        marca.setStrokeWidth(alto * 1.4f);
        marca.setColor(Color.rgb(10, 20, 35));
        lienzo.drawArc(destino, 90 - barrido / 2, barrido, false, marca);
        marca.setStrokeCap(Paint.Cap.BUTT);

        // Texto: arco de izquierda a derecha por abajo, para que se lea derecho
        curva.rewind();
        curva.addArc(centroX - radioTexto, centroY - radioTexto,
                centroX + radioTexto, centroY + radioTexto, 180, -180);
        lienzo.drawTextOnPath(nombre, curva, 0, 0, texto);
    }

    /** Inercia y luego ajuste suave para dejar un icono justo al centro. */
    private boolean avanzar() {
        long ahora = System.nanoTime();
        float dt = Math.min(0.05f, (ahora - ultimoCuadro) / 1e9f);
        ultimoCuadro = ahora;
        if (tocando || apps.isEmpty()) return false;

        if (Math.hypot(velX, velY) > 90) {
            despX += velX * dt;
            despY += velY * dt;
            float freno = (float) Math.exp(-3f * dt);
            velX *= freno;
            velY *= freno;
            return true;
        }
        velX = velY = 0;

        if (Math.hypot(metaX - despX, metaY - despY) <= 0.5) return false;
        float avance = 1 - (float) Math.exp(-14f * dt);
        despX += (metaX - despX) * avance;
        despY += (metaY - despY) * avance;
        return true;
    }

    @Override
    public boolean onTouchEvent(MotionEvent e) {
        float x = e.getX(), y = e.getY();
        switch (e.getActionMasked()) {
            case MotionEvent.ACTION_DOWN:
                // Si venia girando, este toque solo la detiene
                arrastrando = Math.hypot(velX, velY) > 90;
                tocando = true;
                velX = velY = 0;
                ultimoX = inicioX = x;
                ultimoY = inicioY = y;
                rastreador = VelocityTracker.obtain();
                rastreador.addMovement(e);
                break;
            case MotionEvent.ACTION_MOVE:
                if (rastreador == null) break;
                rastreador.addMovement(e);
                if (Math.hypot(x - inicioX, y - inicioY) > margenToque) arrastrando = true;
                if (arrastrando) {
                    despX += (x - ultimoX) * 1.2f;
                    despY += (y - ultimoY) * 1.2f;
                }
                ultimoX = x;
                ultimoY = y;
                break;
            case MotionEvent.ACTION_UP:
            case MotionEvent.ACTION_CANCEL:
                tocando = false;
                if (rastreador != null) {
                    rastreador.computeCurrentVelocity(1000);
                    if (arrastrando) {
                        velX = rastreador.getXVelocity();
                        velY = rastreador.getYVelocity();
                    }
                    rastreador.recycle();
                    rastreador = null;
                }
                if (!arrastrando && e.getActionMasked() == MotionEvent.ACTION_UP) abrir(x, y);
                ultimoCuadro = System.nanoTime();
                break;
        }
        invalidate();
        return true;
    }

    /** Bisel tactil o corona: recorre la esfera de arriba abajo. */
    @Override
    public boolean onGenericMotionEvent(MotionEvent e) {
        if (e.getAction() == MotionEvent.ACTION_SCROLL
                && e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) {
            velX = 0;
            velY = e.getAxisValue(MotionEvent.AXIS_SCROLL) * paso * 4;
            ultimoCuadro = System.nanoTime();
            invalidate();
            return true;
        }
        return super.onGenericMotionEvent(e);
    }

    /** Cuantas veces se abre cada app, para acercar al centro las mas usadas. */
    private void contar(String paquete) {
        android.content.SharedPreferences uso = getContext().getSharedPreferences("uso", Context.MODE_PRIVATE);
        uso.edit().putInt(paquete, uso.getInt(paquete, 0) + 1).apply();
    }

    /** Hora y pila en un arco arriba, igual que el nombre abajo. */
    private void dibujarHora(Canvas lienzo) {
        float alto = texto.getTextSize();
        int pila = getContext().getSystemService(android.os.BatteryManager.class)
                .getIntProperty(android.os.BatteryManager.BATTERY_PROPERTY_CAPACITY);
        String patron = android.text.format.DateFormat.is24HourFormat(getContext()) ? "H:mm" : "h:mm";
        String linea = android.text.format.DateFormat.format(patron, System.currentTimeMillis())
                + "   " + pila + "%";
        float radioFondo = Math.min(getWidth(), getHeight()) / 2f - alto * 0.8f;
        float radioTexto = radioFondo - alto * 0.36f;
        float barrido = (float) Math.toDegrees((texto.measureText(linea) + alto * 0.2f) / radioFondo);
        destino.set(centroX - radioFondo, centroY - radioFondo, centroX + radioFondo, centroY + radioFondo);
        marca.setStyle(Paint.Style.STROKE);
        marca.setStrokeCap(Paint.Cap.ROUND);
        marca.setStrokeWidth(alto * 1.3f);
        marca.setColor(Color.argb(225, 10, 20, 35));
        lienzo.drawArc(destino, 270 - barrido / 2, barrido, false, marca);
        marca.setStrokeCap(Paint.Cap.BUTT);
        curva.rewind();
        curva.addArc(centroX - radioTexto, centroY - radioTexto, centroX + radioTexto, centroY + radioTexto, 180, 180);
        int antes = texto.getColor();
        texto.setColor(pila <= 20 ? Color.rgb(255, 120, 100) : Color.WHITE);
        lienzo.drawTextOnPath(linea, curva, 0, 0, texto);
        texto.setColor(antes);
    }

    private void abrir(float x, float y) {
        for (Visible v : visibles) {
            if (Math.hypot(x - v.x, y - v.y) <= v.radio) {
                performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
                try {
                    contar(v.app.abrir.getComponent().getPackageName());
                    getContext().startActivity(v.app.abrir);
                } catch (RuntimeException error) {
                    android.util.Log.w("Esfera", "No se pudo abrir " + v.app.nombre, error);
                }
                return;
            }
        }
    }
}

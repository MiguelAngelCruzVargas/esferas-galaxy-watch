package mx.local.herramientas;

import android.app.Activity;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.RadialGradient;
import android.graphics.Shader;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.HapticFeedbackConstants;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;

import java.time.LocalDate;

/** Contadores del dia con meta. Toca para sumar, deja presionado para restar,
 *  los botones de abajo (o el bisel) cambian de contador. */
public class ContadorActivity extends Activity {
    private static final String[] CLAVES = {"Agua", "Cafe", "Ventas"};
    private static final String[] NOMBRES = {"vasos de agua", "tazas de caf\u00e9", "ventas"};
    private static final int[] METAS = {8, 3, 10};
    private static final int[] COLORES = {0xFF4CC9F0, 0xFFE8956F, 0xFF35E0A8};
    private static final long ANIMA = 4000;  // despues se queda quieto para cuidar la pila

    private final Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private View vista;
    private int actual;
    private long movido, tocado;
    private int signo = 1;
    private float nivel;  // lo dibujado, que persigue al valor real
    private boolean largo;
    private float xBajada, yBajada;

    private final Runnable restar = () -> {
        largo = true;
        cambiar(-1);
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        actual = getSharedPreferences("contador", MODE_PRIVATE).getInt("ultimo", 0);
        vista = new View(this) {
            @Override
            protected void onDraw(Canvas c) {
                dibujar(c, getWidth());
                if (SystemClock.uptimeMillis() - movido < ANIMA) postInvalidateDelayed(33);
            }

            @Override
            public boolean onTouchEvent(MotionEvent e) {
                float escala = 450f / getWidth();
                float x = e.getX() * escala, y = e.getY() * escala;
                switch (e.getAction()) {
                    case MotionEvent.ACTION_DOWN:
                        largo = false;
                        xBajada = x;
                        yBajada = y;
                        if (y < 335) reloj.postDelayed(restar, 550);
                        break;
                    case MotionEvent.ACTION_MOVE:
                        if (Math.hypot(x - xBajada, y - yBajada) > 30) reloj.removeCallbacks(restar);
                        break;
                    case MotionEvent.ACTION_UP:
                        reloj.removeCallbacks(restar);
                        if (largo || Math.hypot(x - xBajada, y - yBajada) > 30) break;
                        if (y >= 335) elegir(x < 188 ? 0 : x < 262 ? 1 : 2);
                        else cambiar(1);
                        break;
                    default:
                        reloj.removeCallbacks(restar);
                }
                return true;
            }

            @Override
            public boolean onGenericMotionEvent(MotionEvent e) {
                if (e.getAction() == MotionEvent.ACTION_SCROLL && e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) {
                    elegir((actual + (e.getAxisValue(MotionEvent.AXIS_SCROLL) < 0 ? 1 : 2)) % 3);
                    return true;
                }
                return false;
            }
        };
        vista.setFocusable(true);
        vista.setFocusableInTouchMode(true);
        setContentView(vista);
    }

    @Override
    protected void onResume() {
        super.onResume();
        movido = SystemClock.uptimeMillis();
        nivel = 0;
        vista.requestFocus();
        vista.invalidate();
    }

    /** Los contadores empiezan de cero cada dia. */
    private SharedPreferences datos() {
        SharedPreferences s = getSharedPreferences("contador", MODE_PRIVATE);
        String hoy = LocalDate.now().toString();
        if (!hoy.equals(s.getString("dia", ""))) s.edit().clear().putString("dia", hoy).apply();
        return s;
    }

    private void elegir(int i) {
        actual = i;
        nivel = 0;
        datos().edit().putInt("ultimo", i).apply();
        movido = SystemClock.uptimeMillis();
        vista.performHapticFeedback(HapticFeedbackConstants.CLOCK_TICK);
        vista.invalidate();
    }

    private void cambiar(int cuanto) {
        int antes = datos().getInt(CLAVES[actual], 0);
        int ahora = Math.max(0, antes + cuanto);
        datos().edit().putInt(CLAVES[actual], ahora).apply();
        movido = tocado = SystemClock.uptimeMillis();
        signo = cuanto;
        if (cuanto > 0 && ahora == METAS[actual]) Lienzo.vibrar(this, 0, 120, 80, 120, 80, 400);
        else vista.performHapticFeedback(cuanto > 0 ? HapticFeedbackConstants.VIRTUAL_KEY
                : HapticFeedbackConstants.LONG_PRESS);
        vista.invalidate();
    }

    private static int alfa(int color, int a) {
        return (color & 0x00FFFFFF) | (a << 24);
    }

    private void dibujar(Canvas c, int ancho) {
        c.drawColor(0xFF0B0B0C);
        c.scale(ancho / 450f, ancho / 450f);
        SharedPreferences s = datos();
        int valor = s.getInt(CLAVES[actual], 0);
        int meta = METAS[actual], color = COLORES[actual];
        long ahora = SystemClock.uptimeMillis();
        float objetivo = Math.min(1f, valor / (float) meta);
        nivel += (objetivo - nivel) * 0.18f;
        if (ahora - movido >= ANIMA - 100) nivel = objetivo;
        float desde = (ahora - tocado) / 600f;  // 0 a 1 despues de un toque
        boolean golpe = desde < 1f;

        // Resplandor de fondo
        p.setStyle(Paint.Style.FILL);
        p.setShader(new RadialGradient(225, 200, 230, alfa(color, golpe ? (int) (120 - 70 * desde) : 50),
                alfa(color, 0), Shader.TileMode.CLAMP));
        c.drawCircle(225, 225, 225, p);
        p.setShader(null);

        // Aro: un tramo por cada unidad de la meta
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeCap(Paint.Cap.ROUND);
        float tramo = 360f / meta;
        for (int i = 0; i < meta; i++) {
            boolean lleno = i < valor;
            p.setStrokeWidth(lleno ? 18 : 10);
            p.setColor(lleno ? color : 0x33FFFFFF);
            c.drawArc(18, 18, 432, 432, -90 + i * tramo + 4, tramo - 8, false, p);
        }

        // Dibujo del contador actual, con un pequeno brinco al tocar
        c.save();
        float brinco = golpe ? (float) Math.sin(desde * Math.PI) * 0.18f : 0;
        c.scale(1 + brinco, 1 + brinco, 225, 110);
        icono(c, actual, 225, 108, 1f, color, nivel, ahora);
        c.restore();

        // Numero grande
        p.setStyle(Paint.Style.FILL);
        p.setTextAlign(Paint.Align.CENTER);
        p.setFakeBoldText(true);
        p.setColor(0xFFFFFFFF);
        p.setTextSize(118 * (1 + brinco));
        c.drawText(String.valueOf(valor), 225, 272, p);
        p.setFakeBoldText(false);
        p.setTextSize(27);
        p.setColor(valor >= meta ? color : 0xFFA9A6A0);
        c.drawText(valor >= meta ? "\u00a1meta cumplida!" : NOMBRES[actual] + " de " + meta, 225, 312, p);

        // "+1" que sube y se desvanece
        if (golpe) {
            p.setFakeBoldText(true);
            p.setTextSize(40);
            p.setColor(alfa(color, (int) (255 * (1 - desde))));
            c.drawText(signo > 0 ? "+1" : "\u22121", 330, 220 - 70 * desde, p);
            p.setFakeBoldText(false);
        }

        // Botones para cambiar de contador
        for (int i = 0; i < 3; i++) {
            float x = 151 + i * 74, y = i == 1 ? 378 : 366;
            p.setStyle(Paint.Style.FILL);
            p.setColor(i == actual ? alfa(COLORES[i], 70) : 0xFF1C1C1E);
            c.drawCircle(x, y, 31, p);
            if (i == actual) {
                p.setStyle(Paint.Style.STROKE);
                p.setStrokeWidth(4);
                p.setColor(COLORES[i]);
                c.drawCircle(x, y, 31, p);
            }
            icono(c, i, x, y, 0.34f, i == actual ? COLORES[i] : 0xFF8C877D, 1f, 0);
        }
    }

    /** Gota, taza o moneda, centradas en (x, y) y de unos 110 de alto a escala 1. */
    private void icono(Canvas c, int cual, float x, float y, float escala, int color, float lleno, long t) {
        c.save();
        c.translate(x, y);
        c.scale(escala, escala);
        p.setStrokeCap(Paint.Cap.ROUND);
        p.setStrokeJoin(Paint.Join.ROUND);
        Path forma = new Path();
        if (cual == 0) {
            forma.moveTo(0, -58);
            forma.cubicTo(18, -30, 44, -6, 44, 16);
            forma.cubicTo(44, 42, 24, 58, 0, 58);
            forma.cubicTo(-24, 58, -44, 42, -44, 16);
            forma.cubicTo(-44, -6, -18, -30, 0, -58);
            llenar(c, forma, color, lleno, -58, 58, t);
        } else if (cual == 1) {
            forma.moveTo(-46, -22);
            forma.lineTo(30, -22);
            forma.lineTo(26, 30);
            forma.quadTo(22, 52, -8, 52);
            forma.quadTo(-38, 52, -42, 30);
            forma.close();
            llenar(c, forma, color, lleno, -22, 52, t);
            p.setStyle(Paint.Style.STROKE);
            p.setStrokeWidth(8);
            p.setColor(color);
            c.drawArc(14, -10, 54, 28, -80, 170, false, p);
            p.setStrokeWidth(6);
            float vaiven = (float) Math.sin(t / 260.0) * 6;
            for (int i = -1; i <= 1; i++) {  // vapor
                Path vapor = new Path();
                vapor.moveTo(-8 + i * 20, -32);
                vapor.quadTo(-8 + i * 20 + vaiven, -42, -8 + i * 20, -54);
                c.drawPath(vapor, p);
            }
        } else {
            forma.addCircle(0, 0, 54, Path.Direction.CW);
            llenar(c, forma, color, lleno, -54, 54, t);
            p.setStyle(Paint.Style.FILL);
            p.setTextAlign(Paint.Align.CENTER);
            p.setFakeBoldText(true);
            p.setTextSize(72);
            p.setColor(0xFFFFFFFF);
            c.drawText("$", 0, 25, p);
            p.setFakeBoldText(false);
        }
        c.restore();
    }

    /** Contorno con un liquido adentro que sube segun el avance y hace olas. */
    private void llenar(Canvas c, Path forma, int color, float lleno, float arriba, float abajo, long t) {
        c.save();
        c.clipPath(forma);
        float orilla = abajo - (abajo - arriba) * lleno;
        Path ola = new Path();
        ola.moveTo(-60, abajo + 2);
        for (int x = -60; x <= 60; x += 6) {
            float altura = lleno > 0 && lleno < 1 ? (float) Math.sin(x / 15.0 + t / 180.0) * 5 : 0;
            ola.lineTo(x, orilla + altura);
        }
        ola.lineTo(60, abajo + 2);
        ola.close();
        p.setStyle(Paint.Style.FILL);
        p.setColor(alfa(color, 150));
        c.drawPath(ola, p);
        c.restore();
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(7);
        p.setColor(color);
        c.drawPath(forma, p);
    }
}

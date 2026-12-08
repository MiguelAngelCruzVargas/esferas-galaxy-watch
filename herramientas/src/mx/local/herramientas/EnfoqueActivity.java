package mx.local.herramientas;

import android.app.Activity;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.MotionEvent;
import android.view.View;

import java.util.Locale;

public class EnfoqueActivity extends Activity {
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private View vista;

    private final Runnable cada = new Runnable() {
        @Override
        public void run() {
            vista.invalidate();
            reloj.postDelayed(this, 1000);
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        vista = new View(this) {
            @Override
            protected void onDraw(Canvas c) {
                dibujar(c, getWidth());
            }

            @Override
            public boolean onTouchEvent(MotionEvent e) {
                if (e.getAction() == MotionEvent.ACTION_UP && e.getY() > getHeight() * 0.68f) {
                    if (FaseReceiver.datos(getContext()).getString("fase", "").isEmpty()) {
                        FaseReceiver.iniciar(getContext(), "trabajo", FaseReceiver.TRABAJO);
                    } else {
                        FaseReceiver.cancelar(getContext());
                    }
                    invalidate();
                }
                return true;
            }
        };
        setContentView(vista);
    }

    @Override
    protected void onResume() {
        super.onResume();
        reloj.post(cada);
    }

    @Override
    protected void onPause() {
        super.onPause();
        reloj.removeCallbacks(cada);
    }

    private void dibujar(Canvas c, int ancho) {
        c.drawColor(Lienzo.FONDO);
        c.scale(ancho / 450f, ancho / 450f);
        String fase = FaseReceiver.datos(this).getString("fase", "");
        long total = fase.equals("descanso") ? FaseReceiver.DESCANSO : FaseReceiver.TRABAJO;
        long resta = fase.isEmpty() ? total
                : Math.max(0, FaseReceiver.datos(this).getLong("fin", 0) - System.currentTimeMillis());
        int color = fase.equals("descanso") ? 0xFF9BC48A : Lienzo.CORAL;

        Paint aro = new Paint(Paint.ANTI_ALIAS_FLAG);
        aro.setStyle(Paint.Style.STROKE);
        aro.setStrokeWidth(18);
        aro.setStrokeCap(Paint.Cap.ROUND);
        aro.setColor(0xFF2E2C29);
        c.drawCircle(225, 225, 208, aro);
        if (!fase.isEmpty()) {
            aro.setColor(color);
            c.drawArc(17, 17, 433, 433, -90, 360f * resta / total, false, aro);
        }

        int seg = (int) Math.ceil(resta / 1000.0);
        Lienzo.mascota(c, 165, 56, color, fase.isEmpty() ? 0 : seg, seg % 7 == 0);
        Lienzo.texto(c, String.format(Locale.ROOT, "%02d:%02d", seg / 60, seg % 60), 238, 100, Lienzo.CREMA);
        Lienzo.texto(c, fase.equals("trabajo") ? "a concentrarse"
                : fase.equals("descanso") ? "descansa" : "25 + 5 minutos", 284, 28, Lienzo.GRIS);
        Lienzo.pildora(c, 125, 316, 200, 74, 0xFF1F1E1C, color);
        Lienzo.texto(c, fase.isEmpty() ? "Empezar" : "Parar", 365, 34, Lienzo.CREMA);
    }
}

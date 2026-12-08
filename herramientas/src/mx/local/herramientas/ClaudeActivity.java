package mx.local.herramientas;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.MotionEvent;
import android.view.View;

import org.json.JSONObject;

public class ClaudeActivity extends Activity {
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private View vista;
    private int tic;

    private final Runnable cada = new Runnable() {
        @Override
        public void run() {
            tic++;
            if (!VigiaService.activo && tic % 5 == 1) consultarUnaVez();
            vista.invalidate();
            reloj.postDelayed(this, 1000);
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        if (checkSelfPermission("android.permission.POST_NOTIFICATIONS") != 0) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 1);
        }
        vista = new View(this) {
            @Override
            protected void onDraw(Canvas c) {
                dibujar(c, getWidth());
            }

            @Override
            public boolean onTouchEvent(MotionEvent e) {
                if (e.getAction() == MotionEvent.ACTION_UP && e.getY() > getHeight() * 0.7f) alternar();
                return true;
            }
        };
        setContentView(vista);
    }

    @Override
    protected void onResume() {
        super.onResume();
        tic = 0;
        reloj.post(cada);
    }

    @Override
    protected void onPause() {
        super.onPause();
        reloj.removeCallbacks(cada);
    }

    private void consultarUnaVez() {
        new Thread(() -> {
            try {
                JSONObject r = Red.consultar(null);
                VigiaService.estado = r.getString("estado");
                VigiaService.proyecto = r.optString("proyecto");
                VigiaService.desde = SystemClock.elapsedRealtime() - r.optLong("hace") * 1000;
            } catch (Exception e) {
                VigiaService.estado = "sin conexion";
            }
        }).start();
    }

    private void alternar() {
        Intent servicio = new Intent(this, VigiaService.class);
        if (VigiaService.activo) {
            VigiaService.activo = false;
            stopService(servicio);
        } else {
            startForegroundService(servicio);
        }
        reloj.postDelayed(vista::invalidate, 200);
    }

    /** Aro de 60 puntos: se llena segundo a segundo mientras trabaja y parpadea si te necesita. */
    private void aro(Canvas c, String e, int color) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setStrokeCap(Paint.Cap.ROUND);
        int llenos = e.equals("trabajando") ? tic % 60 + 1
                : e.equals("listo") || (e.equals("esperando") && tic % 2 == 0) ? 60 : 0;
        for (int i = 0; i < 60; i++) {
            p.setStrokeWidth(i < llenos ? 9 : 5);
            p.setColor(i < llenos ? color : 0xFF34322E);
            c.save();
            c.rotate(i * 6, 225, 225);
            c.drawLine(225, 12, 225, i % 5 == 0 ? 34 : 27, p);
            c.restore();
        }
    }

    private void dibujar(Canvas c, int ancho) {
        c.drawColor(Lienzo.FONDO);
        c.scale(ancho / 450f, ancho / 450f);
        String e = VigiaService.estado;
        boolean trabajando = e.equals("trabajando"), esperando = e.equals("esperando");
        int color = esperando ? 0xFFF2B84B : e.equals("listo") ? 0xFF9BC48A : Lienzo.CORAL;
        int paso = trabajando ? tic : 0;
        aro(c, e, color);
        Lienzo.mascota(c, 165, 50 - (trabajando && tic % 2 == 0 ? 7 : 0), color, paso, tic % 7 == 0);

        String titulo = esperando ? "Te necesita" : trabajando ? "Trabajando"
                : e.equals("listo") ? "Listo" : e.isEmpty() ? "Conectando"
                : e.equals("sin wifi") ? "Sin Wi-Fi" : "No veo tu PC";
        Lienzo.texto(c, titulo, 205, 54, Lienzo.CREMA);
        String detalle = e.isEmpty() ? "buscando tu PC..." : e.equals("sin wifi") ? "activa el Wi-Fi"
                : e.equals("sin conexion") ? "mismo Wi-Fi y PC encendida" : VigiaService.proyecto;
        if (detalle.length() > 20) detalle = detalle.substring(0, 18) + "..";
        if (trabajando || esperando || e.equals("listo")) {
            long s = (SystemClock.elapsedRealtime() - VigiaService.desde) / 1000;
            String lleva = s < 60 ? s + " s" : s < 3600 ? s / 60 + " min" : s / 3600 + " h";
            detalle = detalle.isEmpty() ? lleva : detalle + " - " + lleva;
        }
        Lienzo.texto(c, detalle, 250, 28, Lienzo.GRIS);
        Lienzo.texto(c, VigiaService.activo ? "te aviso vibrando" : "avisos de Claude en tu PC",
                292, 24, VigiaService.activo ? color : Lienzo.GRIS);

        boolean on = VigiaService.activo;
        Lienzo.pildora(c, 115, 325, 220, 78, on ? Lienzo.CORAL : 0xFF1F1E1C, Lienzo.CORAL);
        Lienzo.texto(c, on ? "Detener" : "Vigilar", 376, 36, on ? Lienzo.FONDO : Lienzo.CREMA);
    }
}

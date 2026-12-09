package mx.local.herramientas;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.MotionEvent;
import android.view.View;

import org.json.JSONObject;

/** En que va Claude Code. Usa la conexion solo mientras la pantalla esta encendida. */
public class ClaudeActivity extends Activity {
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private View vista;
    private ConnectivityManager.NetworkCallback red;
    private volatile Network wifi;
    private String estado = "", proyecto = "", tarea = "", paso = "";
    private long desde, abierto;
    private int tic, consultado;

    private final Runnable cada = new Runnable() {
        @Override
        public void run() {
            tic++;
            if (wifi != null && (consultado == 0 || tic - consultado >= 4)) consultar();
            if (wifi == null && SystemClock.elapsedRealtime() - abierto > 9000) estado = "sin wifi";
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
                if (e.getAction() != MotionEvent.ACTION_UP) return true;
                if (e.getY() < getHeight() * 0.22f) {  // tocar la mascota o la rueda: ajustes
                    startActivity(new Intent(ClaudeActivity.this, AjustesActivity.class));
                    return true;
                }
                if (e.getY() < getHeight() * 0.7f) return true;
                if (e.getX() < getWidth() / 2f) alternar();
                else startActivity(new Intent(ClaudeActivity.this, ChatActivity.class).putExtra("hablar", true));
                return true;
            }
        };
        setContentView(vista);
    }

    @Override
    protected void onResume() {
        super.onResume();
        tic = 0;
        consultado = 0;
        abierto = SystemClock.elapsedRealtime();
        red = new ConnectivityManager.NetworkCallback() {
            @Override
            public void onAvailable(Network n) {
                wifi = n;
            }

            @Override
            public void onLost(Network n) {
                wifi = null;
            }
        };
        getSystemService(ConnectivityManager.class).requestNetwork(Red.pedido(), red);
        reloj.post(cada);
    }

    @Override
    protected void onPause() {
        super.onPause();
        reloj.removeCallbacks(cada);
        getSystemService(ConnectivityManager.class).unregisterNetworkCallback(red);
        wifi = null;
    }

    private void consultar() {
        consultado = tic;
        Network n = wifi;
        new Thread(() -> {
            try {
                JSONObject r = Red.consultar(n);
                runOnUiThread(() -> {
                    estado = r.optString("estado");
                    proyecto = r.optString("proyecto");
                    tarea = r.optString("tarea");
                    paso = r.optString("paso");
                    desde = SystemClock.elapsedRealtime() - r.optLong("hace") * 1000;
                    JSONObject permiso = r.optJSONObject("permiso");
                    if (permiso != null) startActivity(PermisoActivity.para(ClaudeActivity.this, permiso));
                    vista.invalidate();
                });
            } catch (Exception e) {
                runOnUiThread(() -> estado = "sin conexion");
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

    /** Rueda de ajustes: 8 dientes y un hueco. */
    private void engrane(Canvas c, float x, float y) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(Lienzo.GRIS);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(5);
        c.drawCircle(x, y, 11, p);
        p.setStrokeWidth(7);
        p.setStrokeCap(Paint.Cap.ROUND);
        for (int i = 0; i < 8; i++) {
            c.save();
            c.rotate(i * 45, x, y);
            c.drawLine(x, y - 15, x, y - 19, p);
            c.restore();
        }
    }

    /** Aro de 60 puntos: se llena segundo a segundo mientras trabaja y parpadea si te necesita. */
    private void aro(Canvas c, int color) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setStrokeCap(Paint.Cap.ROUND);
        int llenos = estado.equals("trabajando") ? tic % 60 + 1
                : estado.equals("listo") || (estado.equals("esperando") && tic % 2 == 0) ? 60 : 0;
        for (int i = 0; i < 60; i++) {
            p.setStrokeWidth(i < llenos ? 8 : 4);
            p.setColor(i < llenos ? color : 0xFF34322E);
            c.save();
            c.rotate(i * 6, 225, 225);
            c.drawLine(225, 8, 225, i % 5 == 0 ? 24 : 19, p);
            c.restore();
        }
    }

    /** Escribe en hasta dos renglones, cortando entre palabras. */
    private void renglones(Canvas c, String s, float y, float tam, int color, int largo) {
        if (s.length() > largo) {
            int corte = s.lastIndexOf(' ', largo);
            if (corte < largo / 2) corte = largo;
            String resto = s.substring(corte).trim();
            if (resto.length() > largo) resto = resto.substring(0, largo - 1) + "…";
            Lienzo.texto(c, s.substring(0, corte), y, tam, color);
            Lienzo.texto(c, resto, y + tam + 4, tam, color);
        } else {
            Lienzo.texto(c, s, y, tam, color);
        }
    }

    private void dibujar(Canvas c, int ancho) {
        c.drawColor(Lienzo.FONDO);
        c.scale(ancho / 450f, ancho / 450f);
        boolean trabajando = estado.equals("trabajando"), esperando = estado.equals("esperando");
        boolean conPc = trabajando || esperando || estado.equals("listo");
        int color = esperando ? 0xFFF2B84B : estado.equals("listo") ? 0xFF9BC48A : Lienzo.CORAL;
        aro(c, color);
        c.save();
        c.translate(225, 40);
        c.scale(0.8f, 0.8f);
        Lienzo.mascota(c, -60, trabajando && tic % 2 == 0 ? -5 : 0, color, trabajando ? tic : 0, tic % 7 == 0);
        c.restore();

        engrane(c, 336, 66);
        String titulo = esperando ? "Te necesita" : trabajando ? "Trabajando"
                : estado.equals("listo") ? "Listo" : estado.isEmpty() ? "Conectando"
                : estado.equals("sin wifi") ? "Sin internet" : "Sin conexión";
        Lienzo.texto(c, titulo, 152, 46, Lienzo.CREMA);
        if (conPc) {
            long s = (SystemClock.elapsedRealtime() - desde) / 1000;
            String lleva = s < 60 ? s + " s" : s < 3600 ? s / 60 + " min" : s / 3600 + " h";
            Lienzo.texto(c, proyecto.isEmpty() ? lleva : proyecto + " · " + lleva, 184, 23, Lienzo.GRIS);
            renglones(c, tarea, 222, 24, Lienzo.CREMA, 28);
            renglones(c, paso, 284, 23, color, 28);
        } else {
            Lienzo.texto(c, estado.equals("sin wifi") ? "revisa el internet" : "intenta otra vez",
                    222, 24, Lienzo.GRIS);
        }

        boolean on = VigiaService.activo;
        Lienzo.pildora(c, 62, 336, 158, 66, on ? Lienzo.CORAL : 0xFF1F1E1C, Lienzo.CORAL);
        Lienzo.pildora(c, 230, 336, 158, 66, 0xFF1F1E1C, Lienzo.CORAL);
        c.save();
        c.translate(-84, 0);
        Lienzo.texto(c, on ? "Cancelar" : "Avísame", 379, 29, on ? Lienzo.FONDO : Lienzo.CREMA);
        c.translate(168, 0);
        Lienzo.texto(c, "Hablar", 379, 29, Lienzo.CREMA);
        c.restore();
    }
}

package mx.local.herramientas;

import android.app.Activity;
import android.content.Intent;
import android.graphics.Canvas;
import android.net.ConnectivityManager;
import android.net.Network;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.MotionEvent;
import android.view.View;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

/** Ajustes: vincular otra PC, ver las PCs vinculadas y quitarlas, y cerrar la sesion de Claude del servidor. */
public class AjustesActivity extends Activity {
    private static final int FILA = 0xFF1F1E1C, BORDE_PC = 0xFF3A3834;
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private View vista;
    private ConnectivityManager.NetworkCallback red;
    private volatile Network wifi;
    private final List<String[]> pcs = new ArrayList<>();   // id, nombre, segundos desde que se uso
    private final List<float[]> zonas = new ArrayList<>();  // y0, y1, tipo, indice de cada renglon tocable
    private boolean claude, cargado;
    private String estado = "Cargando…", mensaje = "";
    private String confirmar;   // "pc" o "claude" mientras se pregunta
    private String[] objetivo;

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
                if (e.getAction() == MotionEvent.ACTION_UP) tocar(e.getX() * 450f / getWidth(), e.getY() * 450f / getHeight());
                return true;
            }
        };
        setContentView(vista);
    }

    @Override
    protected void onResume() {
        super.onResume();
        cargado = false;
        estado = "Cargando…";
        red = new ConnectivityManager.NetworkCallback() {
            @Override
            public void onAvailable(Network n) {
                wifi = n;
                cargar();
            }

            @Override
            public void onLost(Network n) {
                wifi = null;
            }
        };
        getSystemService(ConnectivityManager.class).requestNetwork(Red.pedido(), red);
        reloj.postDelayed(() -> {
            if (wifi == null && !cargado) {
                estado = "Sin internet";
                vista.invalidate();
            }
        }, 9000);
        vista.invalidate();
    }

    @Override
    protected void onPause() {
        super.onPause();
        reloj.removeCallbacksAndMessages(null);
        getSystemService(ConnectivityManager.class).unregisterNetworkCallback(red);
        wifi = null;
    }

    private void cargar() {
        Network n = wifi;
        if (n == null) return;
        new Thread(() -> {
            try {
                JSONObject r = Red.pcs(n);
                JSONArray lista = r.optJSONArray("pcs");
                List<String[]> nuevas = new ArrayList<>();
                for (int i = 0; lista != null && i < lista.length(); i++) {
                    JSONObject p = lista.getJSONObject(i);
                    nuevas.add(new String[]{p.getString("id"), p.optString("nombre", "PC"), String.valueOf(p.optLong("hace"))});
                }
                boolean conClaude = r.optBoolean("claude");
                runOnUiThread(() -> {
                    pcs.clear();
                    pcs.addAll(nuevas);
                    claude = conClaude;
                    cargado = true;
                    vista.invalidate();
                });
            } catch (Exception e) {
                runOnUiThread(() -> {
                    estado = "Sin conexión";
                    vista.invalidate();
                });
            }
        }).start();
    }

    private void tocar(float x, float y) {
        if (!mensaje.isEmpty()) return;
        if (confirmar != null) {
            if (y < 296 || y > 372) return;
            if (x < 225) {
                confirmar = null;
            } else {
                ejecutar();
            }
            vista.invalidate();
            return;
        }
        for (float[] z : zonas) {
            if (y < z[0] || y > z[1]) continue;
            int tipo = (int) z[2], i = (int) z[3];
            if (tipo == 0) {
                startActivity(new Intent(this, VincularActivity.class));
            } else if (tipo == 1) {
                objetivo = pcs.get(i);
                confirmar = "pc";
            } else if (claude) {
                confirmar = "claude";
            } else {
                startActivity(new Intent(this, LlaveActivity.class));
            }
            vista.invalidate();
            return;
        }
    }

    private void ejecutar() {
        Network n = wifi;
        String que = confirmar;
        String id = objetivo == null ? "" : objetivo[0];
        confirmar = null;
        if (n == null) {
            mensaje = "Sin internet";
            reloj.postDelayed(() -> {
                mensaje = "";
                vista.invalidate();
            }, 1500);
            return;
        }
        mensaje = "Quitando…";
        new Thread(() -> {
            boolean ok;
            try {
                ok = que.equals("pc") ? Red.quitarPc(n, id) : Red.salirClaude(n);
            } catch (Exception e) {
                ok = false;
            }
            boolean listo = ok;
            runOnUiThread(() -> {
                mensaje = listo ? "Listo" : "No se pudo";
                vista.invalidate();
                reloj.postDelayed(() -> {
                    mensaje = "";
                    cargar();
                    vista.invalidate();
                }, 1400);
            });
        }).start();
    }

    private static String hace(long s) {
        if (s < 600) return "conectada";
        if (s < 3600) return "vista hace " + s / 60 + " min";
        if (s < 86400) return "vista hace " + s / 3600 + " h";
        return "vista hace " + s / 86400 + " d";
    }

    private static String corto(String s, int max) {
        return s.length() > max ? s.substring(0, max - 1) + "…" : s;
    }

    private float fila(Canvas c, float y, float alto, String texto, String sub, int color, int borde, int tipo, int indice) {
        Lienzo.pildora(c, 75, y, 300, alto, FILA, borde);
        if (sub == null) {
            Lienzo.texto(c, texto, y + alto / 2 + 8, 23, color);
        } else {
            Lienzo.texto(c, texto, y + 28, 23, color);
            Lienzo.texto(c, sub, y + 50, 16, Lienzo.GRIS);
        }
        zonas.add(new float[]{y, y + alto, tipo, indice});
        return y + alto + 6;
    }

    private void dibujar(Canvas c, int ancho) {
        c.drawColor(Lienzo.FONDO);
        c.scale(ancho / 450f, ancho / 450f);
        zonas.clear();
        if (!mensaje.isEmpty()) {
            Lienzo.texto(c, mensaje, 238, 40, mensaje.equals("No se pudo") || mensaje.equals("Sin internet") ? 0xFFE5736A : 0xFF9BC48A);
            return;
        }
        if (confirmar != null) {
            boolean esPc = confirmar.equals("pc");
            Lienzo.texto(c, esPc ? "¿Quitar esta PC?" : "¿Cerrar sesión?", 120, 36, Lienzo.CREMA);
            Lienzo.texto(c, esPc ? corto(objetivo[1], 18) : "de Claude en el servidor", 170, 26, Lienzo.CORAL);
            Lienzo.texto(c, esPc ? "Dejará de avisarte" : "Tendrás que escanear el QR", 214, 20, Lienzo.GRIS);
            Lienzo.texto(c, esPc ? "y de pedirte permisos." : "otra vez para volver a entrar.", 240, 20, Lienzo.GRIS);
            Lienzo.pildora(c, 62, 300, 158, 66, FILA, Lienzo.CORAL);
            Lienzo.pildora(c, 230, 300, 158, 66, Lienzo.CORAL, Lienzo.CORAL);
            c.save();
            c.translate(-84, 0);
            Lienzo.texto(c, "No", 345, 29, Lienzo.CREMA);
            c.translate(168, 0);
            Lienzo.texto(c, "Sí, quitar", 345, 27, Lienzo.FONDO);
            c.restore();
            return;
        }
        Lienzo.texto(c, "Ajustes", 50, 24, Lienzo.GRIS);
        float y = 68;
        y = fila(c, y, 50, "Vincular otra PC", null, Lienzo.CORAL, Lienzo.CORAL, 0, 0);
        if (!cargado) {
            Lienzo.texto(c, estado, y + 28, 22, Lienzo.GRIS);
            y += 44;
        } else if (pcs.isEmpty()) {
            Lienzo.texto(c, "Sin PCs vinculadas", y + 28, 22, Lienzo.GRIS);
            y += 44;
        } else {
            for (int i = 0; i < Math.min(3, pcs.size()); i++) {
                String[] p = pcs.get(i);
                y = fila(c, y, 62, corto(p[1], 18), hace(Long.parseLong(p[2])), Lienzo.CREMA, BORDE_PC, 1, i);
            }
            if (pcs.size() > 3) {
                Lienzo.texto(c, "y " + (pcs.size() - 3) + " más", y + 20, 18, Lienzo.GRIS);
                y += 26;
            }
        }
        if (cargado) {
            fila(c, y, 50, claude ? "Cerrar sesión de Claude" : "Conectar Claude (QR)", null,
                    claude ? Lienzo.CREMA : Lienzo.CORAL, claude ? BORDE_PC : Lienzo.CORAL, 2, 0);
        }
    }
}

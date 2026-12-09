package mx.local.herramientas;

import android.app.Activity;
import android.app.NotificationManager;
import android.content.Context;
import android.content.Intent;
import android.graphics.drawable.GradientDrawable;
import android.net.ConnectivityManager;
import android.net.Network;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.Gravity;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/** Claude Code pide permiso: se lee que quiere hacer y se contesta Si o No.
 *  La respuesta va firmada junto con lo que se mostro, para que nadie en medio la cambie. */
public class PermisoActivity extends Activity {
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private String id, detalle;
    private TextView si, no, estado;
    private boolean seguro, enviado;

    /** La pantalla de Si / No para un permiso que mando el servidor. */
    static Intent para(Context c, JSONObject p) {
        return new Intent(c, PermisoActivity.class)
                .putExtra("id", p.optString("id"))
                .putExtra("proyecto", p.optString("proyecto"))
                .putExtra("detalle", p.optString("detalle"))
                .putExtra("si", p.optBoolean("si"))
                .putExtra("hasta", System.currentTimeMillis() + 55000)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP);
    }

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        id = getIntent().getStringExtra("id");
        detalle = getIntent().getStringExtra("detalle");
        long queda = getIntent().getLongExtra("hasta", 0) - System.currentTimeMillis();
        if (id == null || detalle == null || queda <= 0) {
            finish();
            return;
        }
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        int lado = getResources().getDisplayMetrics().widthPixels;
        LinearLayout columna = new LinearLayout(this);
        columna.setOrientation(LinearLayout.VERTICAL);
        columna.setGravity(Gravity.CENTER_HORIZONTAL);
        columna.setPadding(lado / 9, lado / 8, lado / 9, lado / 4);
        texto(columna, "Claude pide permiso\n" + getIntent().getStringExtra("proyecto"), 13, Lienzo.CORAL, 0);
        texto(columna, detalle, 14, Lienzo.CREMA, lado / 24);
        boolean puede = getIntent().getBooleanExtra("si", false);
        si = boton(columna, "Sí", 0xFF3F7D4E, lado);
        no = boton(columna, "No", 0xFF8C3B32, lado);
        estado = texto(columna, puede ? "" : "El Sí solo desde la PC", 12, Lienzo.GRIS, lado / 24);
        if (!puede) si.setVisibility(TextView.GONE);
        si.setOnClickListener(v -> {
            if (!seguro) {  // dos toques: un roce no aprueba nada
                seguro = true;
                si.setText("Toca otra vez");
                return;
            }
            contestar("si");
        });
        no.setOnClickListener(v -> contestar("no"));

        ScrollView rollo = new ScrollView(this);
        rollo.setBackgroundColor(Lienzo.FONDO);
        rollo.addView(columna);
        rollo.setFocusable(true);
        rollo.setFocusableInTouchMode(true);
        rollo.setOnGenericMotionListener((v, e) -> {
            if (e.getAction() != MotionEvent.ACTION_SCROLL || !e.isFromSource(InputDevice.SOURCE_ROTARY_ENCODER)) {
                return false;
            }
            rollo.smoothScrollBy(0, (int) (-e.getAxisValue(MotionEvent.AXIS_SCROLL) * lado / 4));
            return true;
        });
        setContentView(rollo);
        rollo.requestFocus();
        reloj.postDelayed(this::finish, queda);
    }

    private TextView texto(LinearLayout padre, String s, int tam, int color, int arriba) {
        TextView t = new TextView(this);
        t.setText(s);
        t.setTextSize(tam);
        t.setTextColor(color);
        t.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2);
        p.topMargin = arriba;
        padre.addView(t, p);
        return t;
    }

    private TextView boton(LinearLayout padre, String s, int color, int lado) {
        TextView t = texto(padre, s, 17, Lienzo.CREMA, lado / 24);
        GradientDrawable fondo = new GradientDrawable();
        fondo.setColor(color);
        fondo.setCornerRadius(lado);
        t.setBackground(fondo);
        t.setPadding(0, lado / 26, 0, lado / 26);
        t.getLayoutParams().width = lado * 6 / 10;
        return t;
    }

    private void contestar(String decision) {
        if (enviado) return;
        enviado = true;
        si.setEnabled(false);
        no.setEnabled(false);
        estado.setText("Enviando…");
        ConnectivityManager conexiones = getSystemService(ConnectivityManager.class);
        ConnectivityManager.NetworkCallback aviso = new ConnectivityManager.NetworkCallback() {
            private boolean usado;

            @Override
            public void onAvailable(Network red) {
                if (usado) return;
                usado = true;
                ConnectivityManager.NetworkCallback yo = this;
                new Thread(() -> {
                    boolean ok = false;
                    try {
                        ok = Red.responder(red, id, decision, firmar(id, decision, detalle));
                    } catch (Exception e) {
                        // se avisa abajo
                    }
                    boolean llego = ok;
                    conexiones.unregisterNetworkCallback(yo);
                    runOnUiThread(() -> terminar(llego ? (decision.equals("si") ? "Aprobado" : "Rechazado")
                            : "No llegó. Contesta en la PC"));
                }).start();
            }

            @Override
            public void onUnavailable() {
                runOnUiThread(() -> terminar("Sin internet. Contesta en la PC"));
            }
        };
        conexiones.requestNetwork(Red.pedido(), aviso, 10000);
    }

    private void terminar(String mensaje) {
        si.setVisibility(TextView.GONE);  // el resultado queda a la vista
        no.setVisibility(TextView.GONE);
        estado.setTextSize(17);
        estado.setTextColor(Lienzo.CREMA);
        estado.setText(mensaje);
        Lienzo.vibrar(this, 0, 60);
        getSystemService(NotificationManager.class).cancel(3);
        reloj.removeCallbacksAndMessages(null);
        reloj.postDelayed(this::finish, 1800);
    }

    private static String hex(byte[] datos) {
        StringBuilder s = new StringBuilder();
        for (byte b : datos) s.append(String.format("%02x", b & 0xff));
        return s.toString();
    }

    private static String firmar(String id, String decision, String detalle) throws Exception {
        String huella = hex(MessageDigest.getInstance("SHA-256").digest(detalle.getBytes(StandardCharsets.UTF_8)));
        Mac mac = Mac.getInstance("HmacSHA256");
        mac.init(new SecretKeySpec(Config.FIRMA.getBytes(StandardCharsets.UTF_8), "HmacSHA256"));
        return hex(mac.doFinal((id + "|" + decision + "|" + huella).getBytes(StandardCharsets.UTF_8)));
    }
}

package mx.local.herramientas;

import android.app.Activity;
import android.app.RemoteInput;
import android.content.Intent;
import android.graphics.Canvas;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.os.Bundle;
import android.view.Gravity;
import android.view.InputDevice;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

/** Platica con Claude: dictas o escribes, la PC pregunta con tu suscripcion y aqui sale la respuesta.
 *  Solo usa Wi-Fi y pantalla mientras espera la respuesta. */
public class ChatActivity extends Activity {
    private ScrollView rollo;
    private TextView pregunta, respuesta, boton;
    private View bicho;
    private ConnectivityManager conexiones;
    private ConnectivityManager.NetworkCallback aviso;
    private boolean esperando;
    private int paso;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        conexiones = getSystemService(ConnectivityManager.class);
        int lado = getResources().getDisplayMetrics().widthPixels;

        LinearLayout columna = new LinearLayout(this);
        columna.setOrientation(LinearLayout.VERTICAL);
        columna.setGravity(Gravity.CENTER_HORIZONTAL);
        columna.setPadding(lado / 9, lado / 9, lado / 9, lado / 4);

        bicho = new View(this) {
            @Override
            protected void onDraw(Canvas c) {
                float e = getWidth() / 120f;
                c.scale(e, e);
                Lienzo.mascota(c, 0, esperando && paso % 2 == 0 ? 0 : 5, Lienzo.CORAL, esperando ? paso : 0, false);
                if (esperando) {
                    paso++;
                    postInvalidateDelayed(350);
                }
            }
        };
        columna.addView(bicho, new LinearLayout.LayoutParams(lado / 4, lado * 85 / 480));
        pregunta = texto(columna, 13, Lienzo.GRIS, lado / 30);
        respuesta = texto(columna, 16, Lienzo.CREMA, lado / 30);
        respuesta.setText("Preguntame algo");
        boton = texto(columna, 16, Lienzo.FONDO, lado / 20);
        boton.setText("Preguntar");
        android.graphics.drawable.GradientDrawable fondo = new android.graphics.drawable.GradientDrawable();
        fondo.setColor(Lienzo.CORAL);
        fondo.setCornerRadius(lado);
        boton.setBackground(fondo);
        boton.setPadding(lado / 12, lado / 28, lado / 12, lado / 28);
        boton.setOnClickListener(v -> escuchar());

        rollo = new ScrollView(this);
        rollo.setBackgroundColor(Lienzo.FONDO);
        rollo.setFillViewport(true);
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
    }

    private TextView texto(LinearLayout padre, int tam, int color, int arriba) {
        TextView t = new TextView(this);
        t.setTextSize(tam);
        t.setTextColor(color);
        t.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-2, -2);
        p.topMargin = arriba;
        padre.addView(t, p);
        return t;
    }

    /** Pantalla del reloj para dictar o escribir. */
    private void escuchar() {
        if (esperando) return;
        RemoteInput entrada = new RemoteInput.Builder("texto").setLabel("Tu pregunta").build();
        Intent i = new Intent("android.support.wearable.input.action.REMOTE_INPUT")
                .putExtra("android.support.wearable.input.extra.REMOTE_INPUTS", new RemoteInput[]{entrada});
        try {
            startActivityForResult(i, 1);
        } catch (RuntimeException e) {
            respuesta.setText("Este reloj no tiene teclado disponible");
        }
    }

    @Override
    protected void onActivityResult(int codigo, int resultado, Intent datos) {
        if (codigo != 1 || datos == null) return;
        Bundle b = RemoteInput.getResultsFromIntent(datos);
        CharSequence t = b == null ? null : b.getCharSequence("texto");
        if (t != null && t.length() > 0) enviar(t.toString());
    }

    private void enviar(String t) {
        esperando = true;
        pregunta.setText(t);
        respuesta.setText("Pensando...");
        boton.setVisibility(View.GONE);
        bicho.invalidate();
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        // Pedir Wi-Fi solo para esta pregunta
        aviso = new ConnectivityManager.NetworkCallback() {
            private boolean enviada;

            @Override
            public void onAvailable(Network red) {
                if (enviada) return;
                enviada = true;
                new Thread(() -> {
                    String r;
                    try {
                        r = Red.preguntar(red, t);
                    } catch (Exception e) {
                        r = "No veo tu PC. Revisa que este encendida y en el mismo Wi-Fi.";
                    }
                    String fin = r;
                    runOnUiThread(() -> terminar(fin));
                }).start();
            }

            @Override
            public void onUnavailable() {
                runOnUiThread(() -> terminar("Sin Wi-Fi en el reloj."));
            }
        };
        conexiones.requestNetwork(new NetworkRequest.Builder()
                .addTransportType(NetworkCapabilities.TRANSPORT_WIFI).build(), aviso, 12000);
    }

    private void terminar(String r) {
        if (!esperando) return;
        esperando = false;
        soltarRed();
        respuesta.setText(r);
        boton.setText("Otra pregunta");
        boton.setVisibility(View.VISIBLE);
        bicho.invalidate();
        rollo.scrollTo(0, 0);
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        if (!isDestroyed()) Lienzo.vibrar(this, 0, 80);
    }

    private void soltarRed() {
        if (aviso == null) return;
        conexiones.unregisterNetworkCallback(aviso);
        aviso = null;
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        esperando = false;
        soltarRed();
    }
}

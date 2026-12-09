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
import android.media.MediaRecorder;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONObject;

import java.io.File;
import java.nio.file.Files;

/** Platica con Claude por voz: el reloj graba, tu PC lo pasa a texto y pregunta con tu suscripcion.
 *  El microfono solo se abre al tocar "Hablar" y el Wi-Fi solo mientras llega la respuesta. */
public class ChatActivity extends Activity {
    private ScrollView rollo;
    private TextView pregunta, respuesta, boton;
    private View bicho;
    private ConnectivityManager conexiones;
    private ConnectivityManager.NetworkCallback aviso;
    private boolean esperando;
    private int paso;
    private final Handler tiempo = new Handler(Looper.getMainLooper());
    private MediaRecorder grabadora;
    private long inicio, ultimaVoz;
    private boolean hablo;
    private TextView escribir;

    private interface Pedido {
        JSONObject hacer(Network red) throws Exception;
    }

    /** Escucha el volumen: manda solo cuando dejas de hablar (o a los 20 segundos). */
    private final Runnable oido = new Runnable() {
        @Override
        public void run() {
            if (grabadora == null) return;
            long ahora = SystemClock.elapsedRealtime();
            if (grabadora.getMaxAmplitude() > 1800) {
                hablo = true;
                ultimaVoz = ahora;
            }
            if (!hablo && ahora - inicio > 7000) {
                soltarMicrofono();
                reposo("No te escuché");
            } else if ((hablo && ahora - ultimaVoz > 1600) || ahora - inicio > 20000) {
                mandarVoz();
            } else {
                tiempo.postDelayed(this, 150);
            }
        }
    };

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
        respuesta.setText("Pregúntame algo");
        boton = texto(columna, 16, Lienzo.FONDO, lado / 20);
        boton.setText("Hablar");
        android.graphics.drawable.GradientDrawable fondo = new android.graphics.drawable.GradientDrawable();
        fondo.setColor(Lienzo.CORAL);
        fondo.setCornerRadius(lado);
        boton.setBackground(fondo);
        boton.setPadding(lado / 12, lado / 28, lado / 12, lado / 28);
        boton.setOnClickListener(v -> {
            if (grabadora != null) mandarVoz();
            else hablar();
        });
        escribir = texto(columna, 13, Lienzo.GRIS, lado / 24);
        escribir.setText("o escribe");
        escribir.setPadding(lado / 10, lado / 40, lado / 10, lado / 40);
        escribir.setOnClickListener(v -> escuchar());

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
        if (b == null && getIntent().getBooleanExtra("hablar", false)) hablar();
    }

    private void hablar() {
        if (esperando || grabadora != null) return;
        if (checkSelfPermission("android.permission.RECORD_AUDIO") != 0) {
            requestPermissions(new String[]{"android.permission.RECORD_AUDIO"}, 2);
            return;
        }
        File archivo = new File(getCacheDir(), "voz.m4a");
        try {
            grabadora = new MediaRecorder(this);
            grabadora.setAudioSource(MediaRecorder.AudioSource.MIC);
            grabadora.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4);
            grabadora.setAudioEncoder(MediaRecorder.AudioEncoder.AAC);
            grabadora.setAudioSamplingRate(16000);
            grabadora.setAudioChannels(1);
            grabadora.setAudioEncodingBitRate(32000);
            grabadora.setOutputFile(archivo);
            grabadora.prepare();
            grabadora.start();
        } catch (Exception e) {
            soltarMicrofono();
            reposo("No pude usar el micrófono");
            return;
        }
        inicio = SystemClock.elapsedRealtime();
        hablo = false;
        pregunta.setText("");
        respuesta.setText("Te escucho…");
        boton.setText("Enviar");
        escribir.setVisibility(View.GONE);
        rollo.scrollTo(0, 0);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        Lienzo.vibrar(this, 0, 40);
        tiempo.postDelayed(oido, 150);
    }

    @Override
    public void onRequestPermissionsResult(int codigo, String[] permisos, int[] resultados) {
        if (codigo == 2 && resultados.length > 0 && resultados[0] == 0) hablar();
    }

    private void pedirAvisos() {
        if (checkSelfPermission("android.permission.POST_NOTIFICATIONS") != 0) {
            requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 3);
        }
    }

    private void soltarMicrofono() {
        tiempo.removeCallbacks(oido);
        if (grabadora == null) return;
        try {
            grabadora.stop();
        } catch (RuntimeException e) {
            // grabacion demasiado corta
        }
        grabadora.release();
        grabadora = null;
    }

    private void mandarVoz() {
        soltarMicrofono();
        File archivo = new File(getCacheDir(), "voz.m4a");
        try {
            byte[] audio = Files.readAllBytes(archivo.toPath());
            archivo.delete();
            enviar("", red -> Red.voz(red, audio));
        } catch (Exception e) {
            reposo("No se grabó nada");
        }
    }

    private void reposo(String mensaje) {
        respuesta.setText(mensaje);
        boton.setText("Hablar");
        boton.setVisibility(View.VISIBLE);
        escribir.setVisibility(View.VISIBLE);
        getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
    }

    @Override
    protected void onStop() {
        super.onStop();
        if (grabadora != null) {  // si sales mientras graba, no se manda nada
            soltarMicrofono();
            reposo("Pregúntame algo");
        }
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
        if (t != null && t.length() > 0) {
            String escrito = t.toString();
            enviar(escrito, red -> Red.preguntar(red, escrito));
        }
    }

    private void enviar(String t, Pedido pedido) {
        esperando = true;
        pregunta.setText(t);
        respuesta.setText("Pensando...");
        boton.setVisibility(View.GONE);
        escribir.setVisibility(View.GONE);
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
                    String r, dicho = t;
                    try {
                        JSONObject o = pedido.hacer(red);
                        r = o.getString("respuesta");
                        dicho = o.optString("texto", t);
                        JSONObject nuevo = o.optJSONObject("recordatorio");
                        if (nuevo != null) {
                            Recordatorios.guardar(getApplicationContext(), nuevo.getString("que"),
                                    nuevo.getLong("cuando"));
                            runOnUiThread(() -> pedirAvisos());
                        }
                        if (o.optBoolean("borrar")) Recordatorios.borrarTodos(getApplicationContext());
                    } catch (Exception e) {
                        r = "No me pude conectar. Revisa el internet del reloj.";
                    }
                    String fin = r, oido_ = dicho;
                    runOnUiThread(() -> {
                        pregunta.setText(oido_);
                        terminar(fin);
                    });
                }).start();
            }

            @Override
            public void onUnavailable() {
                runOnUiThread(() -> terminar("El reloj no tiene internet."));
            }
        };
        conexiones.requestNetwork(Red.pedido(), aviso, 12000);
    }

    private void terminar(String r) {
        if (!esperando) return;
        esperando = false;
        soltarRed();
        boolean sinCuenta = r.contains("Not logged in") || r.contains("/login");
        reposo(sinCuenta ? "Falta conectar tu cuenta de Claude. Escanea el QR con tu celular." : r);
        if (sinCuenta) startActivity(new Intent(this, LlaveActivity.class));
        bicho.invalidate();
        rollo.scrollTo(0, 0);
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
        soltarMicrofono();
        esperando = false;
        soltarRed();
    }
}

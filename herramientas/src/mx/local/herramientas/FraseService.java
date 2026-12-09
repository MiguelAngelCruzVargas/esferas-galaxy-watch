package mx.local.herramientas;

import android.app.PendingIntent;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.os.BatteryManager;
import android.os.Handler;
import android.os.Looper;
import android.support.wearable.complications.ComplicationData;
import android.support.wearable.complications.ComplicationManager;
import android.support.wearable.complications.ComplicationProviderService;
import android.support.wearable.complications.ComplicationText;
import android.support.wearable.complications.ProviderUpdateRequester;

import java.util.Calendar;

/** El renglon "inteligente" de la caratula Claude. Muestra un recordatorio que ya toca o la frase que
 *  manda la PC. Sin dato, la caratula usa sus propias frases. De noche o con poca pila no se conecta. */
public class FraseService extends ComplicationProviderService {
    private static final long VIGENCIA = 25 * 60 * 1000L;

    static void refrescar(Context c) {
        new ProviderUpdateRequester(c, new ComponentName(c, FraseService.class)).requestUpdateAll();
    }

    @Override
    public void onComplicationUpdate(int id, int tipo, ComplicationManager manejador) {
        if (tipo != ComplicationData.TYPE_LONG_TEXT) {
            manejador.noUpdateRequired(id);
            return;
        }
        String pendiente = Recordatorios.vigente(this);
        if (pendiente != null) {
            mostrar(id, manejador, "! " + pendiente);
            return;
        }
        int pila = getSystemService(BatteryManager.class).getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
        int hora = Calendar.getInstance().get(Calendar.HOUR_OF_DAY);
        if (pila < 20 || hora >= 23 || hora < 7) {
            mostrar(id, manejador, "");
            return;
        }
        SharedPreferences cache = getSharedPreferences("cara", MODE_PRIVATE);
        if (System.currentTimeMillis() - cache.getLong("t", 0) < VIGENCIA) {
            mostrar(id, manejador, cache.getString("frase", ""));
            return;
        }
        pedir(id, manejador, cache);
    }

    /** Enciende el Wi-Fi solo lo que tarda en llegar la frase. */
    private void pedir(int id, ComplicationManager manejador, SharedPreferences cache) {
        Context app = getApplicationContext();
        ConnectivityManager conexiones = app.getSystemService(ConnectivityManager.class);
        Handler principal = new Handler(Looper.getMainLooper());
        ConnectivityManager.NetworkCallback aviso = new ConnectivityManager.NetworkCallback() {
            private boolean enviado;

            @Override
            public void onAvailable(Network red) {
                if (enviado) return;
                enviado = true;
                ConnectivityManager.NetworkCallback yo = this;
                new Thread(() -> {
                    String frase = "";
                    try {
                        frase = Red.cara(red).optString("frase", "");
                    } catch (Exception e) {
                        // sin PC: la caratula sigue con sus frases
                    }
                    String texto = frase.isEmpty() ? "" : "// " + frase;
                    principal.post(() -> {
                        cache.edit().putLong("t", System.currentTimeMillis()).putString("frase", texto).apply();
                        mostrar(id, manejador, texto);
                        conexiones.unregisterNetworkCallback(yo);
                    });
                }).start();
            }

            @Override
            public void onUnavailable() {
                principal.post(() -> mostrar(id, manejador, ""));
            }
        };
        conexiones.requestNetwork(Red.pedido(), aviso, 8000);
    }

    private void mostrar(int id, ComplicationManager manejador, String texto) {
        ComplicationData.Builder dato;
        if (texto == null || texto.isEmpty()) {
            dato = new ComplicationData.Builder(ComplicationData.TYPE_NO_DATA);
        } else {
            PendingIntent abrir = PendingIntent.getActivity(this, 7,
                    new Intent(this, ClaudeActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                    PendingIntent.FLAG_IMMUTABLE);
            dato = new ComplicationData.Builder(ComplicationData.TYPE_LONG_TEXT)
                    .setLongText(ComplicationText.plainText(texto))
                    .setTapAction(abrir);
        }
        manejador.updateComplicationData(id, dato.build());
    }
}

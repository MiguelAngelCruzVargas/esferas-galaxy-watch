package mx.local.herramientas;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Intent;
import android.content.pm.ServiceInfo;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;
import android.os.BatteryManager;
import android.os.IBinder;
import android.os.PowerManager;
import android.os.SystemClock;
import android.util.Log;

import org.json.JSONObject;

/** "Avisame": deja una sola peticion abierta y el reloj duerme hasta que la PC contesta.
 *  Se apaga solo al avisarte que termino, sin nada que esperar, sin red o con poca pila. */
public class VigiaService extends Service {
    static volatile boolean activo;

    private static final long LIMITE = 2 * 60 * 60 * 1000L;
    private static final int PILA_MINIMA = 15;

    private volatile Network wifi;
    private ConnectivityManager conexiones;
    private ConnectivityManager.NetworkCallback red;
    private PowerManager.WakeLock despierto;
    private Thread hilo;

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        if (hilo != null) return START_NOT_STICKY;
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("vigia", "Esperando a Claude",
                NotificationManager.IMPORTANCE_LOW));
        NotificationChannel avisos = new NotificationChannel("avisos", "Claude te avisa",
                NotificationManager.IMPORTANCE_HIGH);
        avisos.enableVibration(false);  // la vibracion la pone la app, distinta para cada caso
        nm.createNotificationChannel(avisos);
        startForeground(1, nota("vigia", "Te aviso cuando termine").setOngoing(true).build(),
                ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);

        activo = true;
        // Solo se toma por ratitos, no todo el tiempo
        despierto = getSystemService(PowerManager.class)
                .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "claude:vigia");
        despierto.setReferenceCounted(false);
        despierto.acquire(10000);

        conexiones = getSystemService(ConnectivityManager.class);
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
        conexiones.requestNetwork(new NetworkRequest.Builder()
                .addTransportType(NetworkCapabilities.TRANSPORT_WIFI).build(), red);

        hilo = new Thread(this::vigilar);
        hilo.start();
        return START_NOT_STICKY;
    }

    private Notification.Builder nota(String canal, String titulo) {
        PendingIntent abrir = PendingIntent.getActivity(this, 0,
                new Intent(this, ClaudeActivity.class), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this, canal)
                .setSmallIcon(R.drawable.claude)
                .setContentTitle(titulo)
                .setContentIntent(abrir);
    }

    private void avisar(String titulo, String proyecto, long... patron) {
        getSystemService(NotificationManager.class).notify(2,
                nota("avisos", titulo).setContentText(proyecto).setAutoCancel(true).build());
        Lienzo.vibrar(this, patron);
    }

    private void vigilar() {
        long fin = SystemClock.elapsedRealtime() + LIMITE;
        double desde = 0;
        int fallos = 0, quietos = 0;
        while (activo && SystemClock.elapsedRealtime() < fin) {
            if (getSystemService(BatteryManager.class)
                    .getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY) < PILA_MINIMA) break;
            try {
                if (wifi == null) {
                    if (++fallos > 20) break;
                    despierto.acquire(4000);
                    Thread.sleep(3000);
                    continue;
                }
                despierto.acquire(6000);  // lo justo para dejar la peticion puesta
                JSONObject r = Red.esperar(wifi, desde);
                despierto.acquire(8000);
                fallos = 0;
                desde = r.getDouble("desde");
                String evento = r.optString("evento");
                Log.i("vigia", "respuesta: " + (evento.isEmpty() ? "nada nuevo" : evento));
                if (evento.equals("esperando")) {
                    avisar("Claude te necesita", r.optString("proyecto"), 0, 150, 100, 150, 100, 150, 100, 500);
                    quietos = 0;
                } else if (evento.equals("listo")) {
                    avisar("Claude termino", r.optString("proyecto"), 0, 400, 150, 400);
                    break;  // ya cumplio: se apaga para no gastar
                } else if (r.optBoolean("activo")) {
                    quietos = 0;
                } else if (++quietos >= 3) {
                    break;  // unos 12 minutos sin nada que esperar
                }
            } catch (InterruptedException e) {
                return;
            } catch (Exception e) {
                Log.w("vigia", "fallo: " + e);
                if (++fallos > 5) break;
                despierto.acquire(12000);
                try {
                    Thread.sleep(10000);
                } catch (InterruptedException i) {
                    return;
                }
            }
        }
        stopSelf();
    }

    @Override
    public void onDestroy() {
        activo = false;
        if (hilo != null) hilo.interrupt();
        if (red != null) conexiones.unregisterNetworkCallback(red);
        if (despierto != null && despierto.isHeld()) despierto.release();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}

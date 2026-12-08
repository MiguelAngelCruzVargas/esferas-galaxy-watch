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
import android.os.IBinder;
import android.os.PowerManager;
import android.os.SystemClock;
import android.util.Log;

import org.json.JSONObject;

/** Mientras esta activo pregunta cada 5 s y vibra cuando Claude termina o pide permiso. */
public class VigiaService extends Service {
    static volatile boolean activo;
    static volatile String estado = "";
    static volatile String proyecto = "";
    static volatile long desde;  // cuando empezo el estado actual

    private static final long LIMITE = 2 * 60 * 60 * 1000L;  // se apaga solo para cuidar la pila

    private volatile Network wifi;
    private ConnectivityManager conexiones;
    private ConnectivityManager.NetworkCallback aviso;
    private PowerManager.WakeLock despierto;
    private Thread hilo;

    @Override
    public int onStartCommand(Intent intent, int flags, int id) {
        if (hilo != null) return START_NOT_STICKY;
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel("vigia", "Vigilando Claude",
                NotificationManager.IMPORTANCE_LOW));
        PendingIntent abrir = PendingIntent.getActivity(this, 0,
                new Intent(this, ClaudeActivity.class), PendingIntent.FLAG_IMMUTABLE);
        Notification n = new Notification.Builder(this, "vigia")
                .setSmallIcon(R.drawable.claude)
                .setContentTitle("Vigilando Claude")
                .setContentIntent(abrir)
                .setOngoing(true)
                .build();
        startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC);

        activo = true;
        estado = "";
        despierto = getSystemService(PowerManager.class)
                .newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "claude:vigia");
        despierto.acquire(LIMITE);

        // El reloj apaga el Wi-Fi si nadie lo pide: se pide mientras se vigila
        conexiones = getSystemService(ConnectivityManager.class);
        aviso = new ConnectivityManager.NetworkCallback() {
            @Override
            public void onAvailable(Network red) {
                wifi = red;
            }

            @Override
            public void onLost(Network red) {
                wifi = null;
            }
        };
        conexiones.requestNetwork(new NetworkRequest.Builder()
                .addTransportType(NetworkCapabilities.TRANSPORT_WIFI).build(), aviso);

        hilo = new Thread(this::vigilar);
        hilo.start();
        return START_NOT_STICKY;
    }

    private void vigilar() {
        long fin = SystemClock.elapsedRealtime() + LIMITE;
        String anterior = "";
        int sinRed = 0;
        long util = SystemClock.elapsedRealtime();  // ultima vez que valio la pena seguir
        while (activo && SystemClock.elapsedRealtime() < fin) {
            if (wifi == null && ++sinRed >= 3) estado = "sin wifi";
            try {
                if (wifi != null) {
                    sinRed = 0;
                    JSONObject r = Red.consultar(wifi);
                    String ahora = r.getString("estado");
                    proyecto = r.optString("proyecto");
                    estado = ahora;
                    desde = SystemClock.elapsedRealtime() - r.optLong("hace") * 1000;
                    if (!ahora.equals(anterior)) Log.i("vigia", anterior + " -> " + ahora);
                    if (!anterior.isEmpty() && !ahora.equals(anterior)) {
                        if (ahora.equals("listo")) Lienzo.vibrar(this, 0, 400, 150, 400);
                        if (ahora.equals("esperando")) Lienzo.vibrar(this, 0, 150, 100, 150, 100, 150, 100, 500);
                    }
                    if (!ahora.equals(anterior) || !ahora.equals("listo")) util = SystemClock.elapsedRealtime();
                    anterior = ahora;
                }
            } catch (Exception e) {
                Log.w("vigia", "fallo: " + e);
                estado = "sin conexion";
            }
            // Para cuidar la pila: se apaga con 5 min sin conexion o 15 min sin nada que hacer
            long margen = estado.startsWith("sin") ? 5 : 15;
            if (SystemClock.elapsedRealtime() - util > margen * 60000) break;
            try {
                Thread.sleep(7000);
            } catch (InterruptedException e) {
                return;
            }
        }
        stopSelf();
    }

    @Override
    public void onDestroy() {
        activo = false;
        if (hilo != null) hilo.interrupt();
        if (aviso != null) conexiones.unregisterNetworkCallback(aviso);
        if (despierto != null && despierto.isHeld()) despierto.release();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}

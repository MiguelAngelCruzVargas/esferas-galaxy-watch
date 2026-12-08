package mx.local.herramientas;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

/** Cambios de fase del temporizador, aunque la pantalla este apagada. */
public class FaseReceiver extends BroadcastReceiver {
    static final long TRABAJO = 25 * 60 * 1000L, DESCANSO = 5 * 60 * 1000L;

    static SharedPreferences datos(Context c) {
        return c.getSharedPreferences("enfoque", Context.MODE_PRIVATE);
    }

    private static PendingIntent pendiente(Context c) {
        return PendingIntent.getBroadcast(c, 0, new Intent(c, FaseReceiver.class), PendingIntent.FLAG_IMMUTABLE);
    }

    static void iniciar(Context c, String fase, long duracion) {
        long fin = System.currentTimeMillis() + duracion;
        datos(c).edit().putString("fase", fase).putLong("fin", fin).apply();
        c.getSystemService(AlarmManager.class)
                .setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, fin, pendiente(c));
    }

    static void cancelar(Context c) {
        c.getSystemService(AlarmManager.class).cancel(pendiente(c));
        datos(c).edit().putString("fase", "").apply();
    }

    @Override
    public void onReceive(Context c, Intent i) {
        String fase = datos(c).getString("fase", "");
        if (fase.equals("trabajo")) {
            Lienzo.vibrar(c, 0, 600, 200, 600);
            iniciar(c, "descanso", DESCANSO);
        } else if (fase.equals("descanso")) {
            Lienzo.vibrar(c, 0, 200, 100, 200, 100, 600);
            datos(c).edit().putString("fase", "").apply();
        }
    }
}

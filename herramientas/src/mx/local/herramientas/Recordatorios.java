package mx.local.herramientas;

import android.app.AlarmManager;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Recordatorios dictados. Viven en el reloj, asi que suenan aunque la PC este apagada. */
public class Recordatorios extends BroadcastReceiver {
    private static final long VISIBLE = 15 * 60 * 1000L;

    private static SharedPreferences datos(Context c) {
        return c.getSharedPreferences("recordatorios", Context.MODE_PRIVATE);
    }

    private static JSONArray lista(Context c) {
        try {
            return new JSONArray(datos(c).getString("lista", "[]"));
        } catch (JSONException e) {
            return new JSONArray();
        }
    }

    private static PendingIntent pendiente(Context c, long cuando, boolean fin) {
        int codigo = (int) (cuando / 1000) * 2 + (fin ? 1 : 0);
        Intent i = new Intent(c, Recordatorios.class).putExtra("cuando", cuando).putExtra("fin", fin);
        return PendingIntent.getBroadcast(c, codigo, i,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
    }

    private static void programar(Context c, long cuando) {
        AlarmManager alarmas = c.getSystemService(AlarmManager.class);
        if (cuando > System.currentTimeMillis()) {
            alarmas.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, cuando, pendiente(c, cuando, false));
        }
        // a los 15 minutos la caratula deja de mostrarlo (sin despertar el reloj)
        alarmas.set(AlarmManager.RTC, cuando + VISIBLE, pendiente(c, cuando, true));
    }

    static void guardar(Context c, String que, long cuando) {
        long ahora = System.currentTimeMillis();
        JSONArray viejos = lista(c), nuevos = new JSONArray();
        for (int i = 0; i < viejos.length(); i++) {
            JSONObject r = viejos.optJSONObject(i);
            if (r != null && r.optLong("cuando") + VISIBLE > ahora) nuevos.put(r);
        }
        try {
            nuevos.put(new JSONObject().put("que", que).put("cuando", cuando));
        } catch (JSONException e) {
            return;
        }
        datos(c).edit().putString("lista", nuevos.toString()).apply();
        programar(c, cuando);
    }

    static void borrarTodos(Context c) {
        JSONArray todos = lista(c);
        AlarmManager alarmas = c.getSystemService(AlarmManager.class);
        for (int i = 0; i < todos.length(); i++) {
            long cuando = todos.optJSONObject(i).optLong("cuando");
            alarmas.cancel(pendiente(c, cuando, false));
            alarmas.cancel(pendiente(c, cuando, true));
        }
        datos(c).edit().remove("lista").apply();
        FraseService.refrescar(c);
    }

    /** El que toca mostrar ahora, o null. */
    static String vigente(Context c) {
        long ahora = System.currentTimeMillis();
        JSONArray todos = lista(c);
        String que = null;
        for (int i = 0; i < todos.length(); i++) {
            JSONObject r = todos.optJSONObject(i);
            long cuando = r.optLong("cuando");
            if (cuando <= ahora + 2000 && ahora < cuando + VISIBLE) que = r.optString("que");
        }
        return que;
    }

    @Override
    public void onReceive(Context c, Intent i) {
        if (Intent.ACTION_BOOT_COMPLETED.equals(i.getAction())) {  // al reiniciar se pierden las alarmas
            JSONArray todos = lista(c);
            for (int n = 0; n < todos.length(); n++) programar(c, todos.optJSONObject(n).optLong("cuando"));
            return;
        }
        long cuando = i.getLongExtra("cuando", 0);
        if (!i.getBooleanExtra("fin", false)) {
            JSONArray todos = lista(c);
            for (int n = 0; n < todos.length(); n++) {
                JSONObject r = todos.optJSONObject(n);
                if (r.optLong("cuando") == cuando) avisar(c, r.optString("que"), (int) (cuando / 1000));
            }
        }
        FraseService.refrescar(c);
    }

    private static void avisar(Context c, String que, int id) {
        NotificationManager avisos = c.getSystemService(NotificationManager.class);
        avisos.createNotificationChannel(
                new NotificationChannel("recordatorios", "Recordatorios", NotificationManager.IMPORTANCE_HIGH));
        avisos.notify(id, new Notification.Builder(c, "recordatorios")
                .setSmallIcon(c.getApplicationInfo().icon)
                .setContentTitle("Recordatorio")
                .setContentText(que)
                .setCategory(Notification.CATEGORY_REMINDER)
                .setAutoCancel(true)
                .build());
        Lienzo.vibrar(c, 0, 400, 200, 400, 200, 400);
    }
}

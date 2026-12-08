package mx.local.esfera;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.os.Bundle;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.IntentFilter;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class MainActivity extends Activity {

    /** Estas apps quedan al centro de la esfera, en este orden. */
    private static final List<String> PRIMERO = Arrays.asList(
            "com.whatsapp",
            "com.samsung.android.wear.shealth",
            "com.samsung.android.dialer",
            "com.google.android.apps.messaging",
            "com.google.android.apps.maps",
            "com.samsung.android.watch.alarm",
            "com.samsung.android.watch.weather");

    private SphereView esfera;
    private String cargadas = "";

    @Override
    protected void onCreate(Bundle estado) {
        super.onCreate(estado);
        esfera = new SphereView(this);
        setContentView(esfera);
    }

    // Redibuja la hora una vez por minuto, solo mientras la esfera esta en pantalla
    private final BroadcastReceiver minuto = new BroadcastReceiver() {
        @Override
        public void onReceive(Context contexto, Intent aviso) {
            esfera.invalidate();
        }
    };

    @Override
    protected void onPause() {
        super.onPause();
        unregisterReceiver(minuto);
    }

    /** Ultima vista de la esfera, para ponerla al instante sobre el menu de Samsung. */
    static Bitmap foto;

    @Override
    protected void onStop() {
        super.onStop();
        if (esfera.getWidth() == 0) return;
        if (foto == null) foto = Bitmap.createBitmap(esfera.getWidth(), esfera.getHeight(), Bitmap.Config.RGB_565);
        esfera.sinHora = true;
        esfera.draw(new Canvas(foto));
        esfera.sinHora = false;
    }

    @Override
    protected void onResume() {
        super.onResume();
        actualizarApps();
        esfera.requestFocus();
        registerReceiver(minuto, new IntentFilter(Intent.ACTION_TIME_TICK));
        esfera.invalidate();
        esfera.post(MenuService::lista);
    }

    /** Al arrastrar cerca de la orilla el reloj lo toma como "atras": se ignora.
     *  Para salir se usa el boton de inicio. */
    @Override
    public void onBackPressed() {
    }

    private void actualizarApps() {
        PackageManager pm = getPackageManager();
        Intent filtro = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER);
        List<ResolveInfo> encontradas = pm.queryIntentActivities(filtro, 0);

        // Cargar iconos cuesta bateria: solo se repite si se instalo, quito o actualizo algo
        List<String> firma = new ArrayList<>();
        for (ResolveInfo r : encontradas) {
            firma.add(r.activityInfo.packageName + "/" + r.activityInfo.name
                    + r.activityInfo.applicationInfo.sourceDir);
        }
        java.util.Collections.sort(firma);
        firma.add(java.time.LocalDate.now().toString());
        if (firma.toString().equals(cargadas)) return;
        cargadas = firma.toString();

        android.content.SharedPreferences uso = getSharedPreferences("uso", MODE_PRIVATE);
        encontradas.sort((a, b) -> {
            // primero las mas usadas; sin historial manda la lista fija
            int ua = uso.getInt(a.activityInfo.packageName, 0), ub = uso.getInt(b.activityInfo.packageName, 0);
            if (ua != ub) return Integer.compare(ub, ua);
            int pa = prioridad(a.activityInfo.packageName);
            int pb = prioridad(b.activityInfo.packageName);
            if (pa != pb) return Integer.compare(pa, pb);
            return a.loadLabel(pm).toString().compareToIgnoreCase(b.loadLabel(pm).toString());
        });

        List<SphereView.App> apps = new ArrayList<>();
        for (ResolveInfo r : encontradas) {
            if (r.activityInfo.packageName.equals(getPackageName())) continue;
            apps.add(new SphereView.App(
                    r.loadLabel(pm).toString(),
                    r.loadIcon(pm),
                    new Intent(Intent.ACTION_MAIN)
                            .addCategory(Intent.CATEGORY_LAUNCHER)
                            .setClassName(r.activityInfo.packageName, r.activityInfo.name)));
        }
        esfera.setApps(apps);
    }

    private static int prioridad(String paquete) {
        int i = PRIMERO.indexOf(paquete);
        return i < 0 ? PRIMERO.size() : i;
    }
}

package mx.local.esfera;

import android.accessibilityservice.AccessibilityService;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.ImageView;

/**
 * Cambia el menu de apps de Samsung por Esfera. En cuanto el menu asoma, lo tapa con la
 * ultima foto de la esfera (guardada en memoria) y hace el cambio por debajo.
 * Solo trabaja cuando la pantalla de Samsung cambia; no hay nada corriendo en segundo plano.
 */
public class MenuService extends AccessibilityService {
    private static final String MENU = "com.samsung.android.wearable.sysui:id/apps_recycler_view";

    private static MenuService activo;

    private final Handler reloj = new Handler(Looper.getMainLooper());
    private final Runnable revisar = this::revisar;
    private final Runnable destapar = this::destapar;
    private ImageView tapa;
    private long cambiado;
    private int intentos;
    private boolean pendiente;

    /** Lo llama Esfera cuando ya esta en pantalla. */
    static void lista() {
        if (activo != null && activo.tapa != null && activo.tapa.getVisibility() == View.VISIBLE) {
            activo.reloj.removeCallbacks(activo.destapar);
            activo.reloj.postDelayed(activo.destapar, 180);
        }
    }

    @Override
    protected void onServiceConnected() {
        activo = this;
        crearTapa();
    }

    @Override
    public boolean onUnbind(Intent intent) {
        if (tapa != null) getSystemService(WindowManager.class).removeViewImmediate(tapa);
        tapa = null;
        activo = null;
        return false;
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent e) {
        // Recien cambiado, los avisos son del menu cerrandose
        if (pendiente || SystemClock.uptimeMillis() - cambiado < 700) return;
        pendiente = true;
        intentos = 0;
        revisar();
    }

    private void revisar() {
        Rect menu = menuVisible();
        if (menu == null) {
            destapar();  // se arrepintio a medio deslizar
        } else {
            tapar();
            if (menu.top <= 10) {
                cambiar();
            } else if (++intentos < 60) {
                reloj.postDelayed(revisar, 25);  // todavia va subiendo
                return;
            } else {
                destapar();
            }
        }
        pendiente = false;
    }

    private Rect menuVisible() {
        AccessibilityNodeInfo raiz = getRootInActiveWindow();
        if (raiz == null) return null;
        for (AccessibilityNodeInfo nodo : raiz.findAccessibilityNodeInfosByViewId(MENU)) {
            if (!nodo.isVisibleToUser()) continue;
            Rect r = new Rect();
            nodo.getBoundsInScreen(r);
            return r;
        }
        return null;
    }

    /** La ventana se crea una sola vez y queda invisible: encenderla es mucho mas rapido que crearla. */
    private void crearTapa() {
        tapa = new ImageView(this);
        tapa.setBackgroundColor(Color.BLACK);
        tapa.setVisibility(View.INVISIBLE);
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.MATCH_PARENT, WindowManager.LayoutParams.MATCH_PARENT,
                WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT);
        p.windowAnimations = 0;
        getSystemService(WindowManager.class).addView(tapa, p);
    }

    private void tapar() {
        if (tapa == null || tapa.getVisibility() == View.VISIBLE) return;
        tapa.setImageBitmap(MainActivity.foto);
        tapa.setVisibility(View.VISIBLE);
        reloj.removeCallbacks(destapar);
        reloj.postDelayed(destapar, 2000);  // nunca se queda tapando
    }

    private void destapar() {
        reloj.removeCallbacks(destapar);
        if (tapa != null) tapa.setVisibility(View.INVISIBLE);
    }

    private void cambiar() {
        cambiado = SystemClock.uptimeMillis();
        // Cerrar primero el menu de Samsung; si no, al salir de Esfera volveria a aparecer
        performGlobalAction(GLOBAL_ACTION_BACK);
        reloj.postDelayed(() -> startActivity(new Intent(this, MainActivity.class)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)), 40);
        reloj.removeCallbacks(destapar);
        reloj.postDelayed(destapar, 900);
    }

    @Override
    public void onInterrupt() {
    }
}

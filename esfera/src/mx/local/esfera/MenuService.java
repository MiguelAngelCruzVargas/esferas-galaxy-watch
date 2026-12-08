package mx.local.esfera;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.IntentFilter;
import android.content.Intent;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.Rect;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.Gravity;
import android.view.MotionEvent;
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

    private static final String SYSUI = "com.samsung.android.wearable.sysui";
    private static final String CARATULA = SYSUI + ":id/item_watchface";
    // al mantener presionado sale el selector de caratulas; ahi la franja taparia "Personalizar"
    private static final String SELECTOR = SYSUI + ":id/w2_watch_face_picker_root";
    // Franja que atrapa la deslizada antes que Samsung: Watch4 (SM-R860) y Watch7 (SM-L300)
    private static final boolean CON_FRANJA = android.os.Build.MODEL.startsWith("SM-R860")
            || android.os.Build.MODEL.startsWith("SM-L300");

    private static MenuService activo;
    private View franja;
    private final Runnable mirarCaratula = this::mirarCaratula;
    private final Runnable otraMirada = this::mirarCaratula;
    // Al prender la pantalla Samsung no avisa de nada: hay que volver a mirar
    private final BroadcastReceiver encendido = new BroadcastReceiver() {
        @Override
        public void onReceive(Context contexto, Intent aviso) {
            reloj.removeCallbacks(mirarCaratula);
            reloj.postDelayed(mirarCaratula, 300);
            reloj.postDelayed(mirarCaratula, 1500);
        }
    };
    private float yInicio;
    private boolean abierta;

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
        if (CON_FRANJA) {
            crearFranja();
            registerReceiver(encendido, new IntentFilter(Intent.ACTION_SCREEN_ON));
            reloj.postDelayed(mirarCaratula, 500);
        }
    }

    @Override
    public boolean onUnbind(Intent intent) {
        if (tapa != null) getSystemService(WindowManager.class).removeViewImmediate(tapa);
        tapa = null;
        if (franja != null) {
            unregisterReceiver(encendido);
            getSystemService(WindowManager.class).removeViewImmediate(franja);
        }
        franja = null;
        activo = null;
        return false;
    }

    @Override
    public void onAccessibilityEvent(AccessibilityEvent e) {
        if (CON_FRANJA) {
            // se mira cuando la pantalla deja de moverse
            reloj.removeCallbacks(mirarCaratula);
            reloj.removeCallbacks(otraMirada);
            reloj.postDelayed(mirarCaratula, 150);
            reloj.postDelayed(otraMirada, 900);  // por si la animacion termina sin avisar
        }
        // Recien cambiado, los avisos son del menu cerrandose
        if (pendiente || SystemClock.uptimeMillis() - cambiado < 700) return;
        pendiente = true;
        intentos = 0;
        revisar();
    }

    private void revisar() {
        Rect menu = visible(MENU);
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

    private Rect visible(String id) {
        AccessibilityNodeInfo raiz = getRootInActiveWindow();
        if (raiz == null) return null;
        for (AccessibilityNodeInfo nodo : raiz.findAccessibilityNodeInfosByViewId(id)) {
            if (!nodo.isVisibleToUser()) continue;
            Rect r = new Rect();
            nodo.getBoundsInScreen(r);
            return r;
        }
        return null;
    }

    /** Zona invisible en la parte de abajo. Solo esta activa mientras se ve la caratula. */
    private void crearFranja() {
        franja = new View(this);
        franja.setVisibility(View.GONE);
        franja.setOnTouchListener((v, e) -> {
            switch (e.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    yInicio = e.getRawY();
                    abierta = false;
                    break;
                case MotionEvent.ACTION_MOVE:
                    if (!abierta && yInicio - e.getRawY() > 18) abrirDesdeFranja();
                    break;
                case MotionEvent.ACTION_UP:
                    // un toque ahi es el boton "apps" de las caratulas
                    if (!abierta) abrirDesdeFranja();
                    break;
                default:
            }
            return true;
        });
        // cubre toda la zona desde la que Samsung deja subir su menu
        int alto = getResources().getDisplayMetrics().heightPixels * 27 / 100;
        WindowManager.LayoutParams p = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.MATCH_PARENT, alto,
                WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL
                        | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
                PixelFormat.TRANSLUCENT);
        p.gravity = Gravity.BOTTOM;
        p.windowAnimations = 0;
        getSystemService(WindowManager.class).addView(franja, p);
    }

    private void abrirDesdeFranja() {
        abierta = true;
        cambiado = SystemClock.uptimeMillis();
        tapar();
        startActivity(new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        reloj.removeCallbacks(destapar);
        reloj.postDelayed(destapar, 900);
        reloj.postDelayed(() -> activarFranja(false), 100);
    }

    private void mirarCaratula() {
        boolean enCaratula = false;
        AccessibilityNodeInfo raiz = getRootInActiveWindow();
        if (raiz != null && SYSUI.contentEquals(raiz.getPackageName()) && visible(MENU) == null
                && visible(SELECTOR) == null) {
            for (AccessibilityNodeInfo nodo : raiz.findAccessibilityNodeInfosByViewId(CARATULA)) {
                Rect r = new Rect();
                nodo.getBoundsInScreen(r);
                enCaratula |= nodo.isVisibleToUser() && r.left == 0 && r.top == 0;
            }
        }
        activarFranja(enCaratula);
    }

    /** Mientras la franja esta activa hay que enterarse de cualquier app que se abra encima,
     *  para quitarla; si no, basta con escuchar a Samsung. */
    private void activarFranja(boolean si) {
        if (franja == null || (franja.getVisibility() == View.VISIBLE) == si) return;
        franja.setVisibility(si ? View.VISIBLE : View.GONE);
        AccessibilityServiceInfo info = getServiceInfo();
        info.packageNames = si ? null : new String[]{SYSUI};
        setServiceInfo(info);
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

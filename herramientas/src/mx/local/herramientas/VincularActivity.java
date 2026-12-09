package mx.local.herramientas;

import android.app.Activity;
import android.graphics.Canvas;
import android.net.ConnectivityManager;
import android.net.Network;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.View;
import android.view.WindowManager;

import org.json.JSONObject;

import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;

import javax.crypto.Mac;
import javax.crypto.SecretKeyFactory;
import javax.crypto.spec.PBEKeySpec;
import javax.crypto.spec.SecretKeySpec;

/** Vincular otra PC: muestra un codigo de 12 letras. Con el se cifran la direccion, la clave y la firma
 *  y se dejan en el servidor 5 minutos y una sola vez (ver claude-reloj\vincular.py, que es el espejo). */
public class VincularActivity extends Activity {
    private static final String ALFABETO = "23456789ABCDEFGHJKMNPQRSTUVWXYZ";
    private static final int VUELTAS = 50000, VUELTAS_ID = 20000;
    private static final long VIGENCIA = 300000;

    private final Handler reloj = new Handler(Looper.getMainLooper());
    private View vista;
    private ConnectivityManager conexiones;
    private ConnectivityManager.NetworkCallback aviso;
    private volatile String codigo = "", estado = "Preparando…";
    private volatile boolean listo, vinculada;
    private long inicio;

    private final Runnable cada = new Runnable() {
        @Override
        public void run() {
            vista.invalidate();
            reloj.postDelayed(this, 1000);
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        vista = new View(this) {
            @Override
            protected void onDraw(Canvas c) {
                dibujar(c, getWidth());
            }
        };
        setContentView(vista);
        inicio = SystemClock.elapsedRealtime();
        conexiones = getSystemService(ConnectivityManager.class);
        aviso = new ConnectivityManager.NetworkCallback() {
            private boolean usada;

            @Override
            public void onAvailable(Network red) {
                if (usada) return;
                usada = true;
                new Thread(() -> trabajar(red)).start();
            }

            @Override
            public void onUnavailable() {
                estado = "Sin internet";
            }
        };
        conexiones.requestNetwork(Red.pedido(), aviso, 15000);
        reloj.post(cada);
    }

    private void trabajar(Network red) {
        try {
            SecureRandom azar = new SecureRandom();
            StringBuilder c = new StringBuilder();
            for (int i = 0; i < 12; i++) c.append(ALFABETO.charAt(azar.nextInt(ALFABETO.length())));
            byte[] sal = new byte[16], nonce = new byte[16];
            azar.nextBytes(sal);
            azar.nextBytes(nonce);
            byte[] k = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256")
                    .generateSecret(new PBEKeySpec(c.toString().toCharArray(), sal, VUELTAS, 512)).getEncoded();
            byte[] cifra = new byte[32], mac = new byte[32];
            System.arraycopy(k, 0, cifra, 0, 32);
            System.arraycopy(k, 32, mac, 0, 32);
            // cada PC lleva su propia clave (no la del reloj): asi se puede quitar sola desde Ajustes
            byte[] claveBytes = new byte[16], idBytes = new byte[6];
            azar.nextBytes(claveBytes);
            azar.nextBytes(idBytes);
            String clavePc = hex(claveBytes);
            byte[] texto = new JSONObject().put("url", Config.BASE).put("clave", clavePc)
                    .put("firma", Config.FIRMA).toString().getBytes(StandardCharsets.UTF_8);
            byte[] cifrado = new byte[texto.length];
            for (int i = 0, bloque = 0; i < texto.length; bloque++) {
                byte[] flujo = hmac(cifra, unir(nonce, entero(bloque)));
                for (int j = 0; j < flujo.length && i < texto.length; j++, i++) cifrado[i] = (byte) (texto[i] ^ flujo[j]);
            }
            byte[] id = SecretKeyFactory.getInstance("PBKDF2WithHmacSHA256").generateSecret(new PBEKeySpec(
                    c.toString().toCharArray(), "reloj-id".getBytes(StandardCharsets.UTF_8), VUELTAS_ID, 64)).getEncoded();
            JSONObject paquete = new JSONObject().put("id", hex(id))
                    .put("sal", hex(sal)).put("nonce", hex(nonce)).put("datos", hex(cifrado))
                    .put("tag", hex(hmac(mac, unir(nonce, cifrado))))
                    .put("pc_id", hex(idBytes))
                    .put("pc_hash", hex(java.security.MessageDigest.getInstance("SHA-256")
                            .digest(clavePc.getBytes(StandardCharsets.UTF_8))));
            if (!Red.ofrecerVinculo(red, paquete)) throw new Exception("el servidor no lo acepto");
            codigo = c.substring(0, 4) + "-" + c.substring(4, 8) + "-" + c.substring(8);
            inicio = SystemClock.elapsedRealtime();
            listo = true;
            estado = "Escríbelo en la PC";
            while (!isDestroyed() && SystemClock.elapsedRealtime() - inicio < VIGENCIA) {
                Thread.sleep(3000);
                if (Red.vinculoReclamado(red)) {
                    vinculada = true;
                    Lienzo.vibrar(this, 0, 120, 80, 120);
                    estado = "PC vinculada";
                    break;
                }
            }
            if (!vinculada) estado = "Venció. Ábrelo de nuevo";
        } catch (InterruptedException e) {
            // se cerro la pantalla
        } catch (Exception e) {
            estado = "No se pudo. Revisa internet";
        } finally {
            reloj.post(() -> {
                try {
                    conexiones.unregisterNetworkCallback(aviso);
                } catch (IllegalArgumentException e) {
                    // ya estaba suelta
                }
            });
        }
    }

    private static byte[] hmac(byte[] llave, byte[] datos) throws Exception {
        Mac m = Mac.getInstance("HmacSHA256");
        m.init(new SecretKeySpec(llave, "HmacSHA256"));
        return m.doFinal(datos);
    }

    private static byte[] unir(byte[] a, byte[] b) {
        byte[] r = new byte[a.length + b.length];
        System.arraycopy(a, 0, r, 0, a.length);
        System.arraycopy(b, 0, r, a.length, b.length);
        return r;
    }

    private static byte[] entero(int n) {
        return new byte[]{(byte) (n >>> 24), (byte) (n >>> 16), (byte) (n >>> 8), (byte) n};
    }

    private static String hex(byte[] d) {
        StringBuilder s = new StringBuilder();
        for (byte b : d) s.append(String.format("%02x", b & 0xff));
        return s.toString();
    }

    private void dibujar(Canvas c, int ancho) {
        c.drawColor(Lienzo.FONDO);
        c.scale(ancho / 450f, ancho / 450f);
        Lienzo.texto(c, "Vincular una PC", 80, 34, Lienzo.CREMA);
        Lienzo.texto(c, Config.BASE.replace("https://", "").replace("http://", ""), 122, 22, Lienzo.GRIS);
        Lienzo.texto(c, listo ? codigo : "· · ·", 215, 46, vinculada ? 0xFF9BC48A : Lienzo.CORAL);
        Lienzo.texto(c, estado, 275, 26, vinculada ? 0xFF9BC48A : Lienzo.CREMA);
        if (listo && !vinculada) {
            long queda = Math.max(0, (VIGENCIA - (SystemClock.elapsedRealtime() - inicio)) / 1000);
            Lienzo.texto(c, String.format("%d:%02d · una sola vez", queda / 60, queda % 60), 325, 22, Lienzo.GRIS);
        }
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        reloj.removeCallbacksAndMessages(null);
    }
}

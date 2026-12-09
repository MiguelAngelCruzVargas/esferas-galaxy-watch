package mx.local.herramientas;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.view.View;
import android.view.WindowManager;

/** Muestra el QR que abre en el celular la pagina para conectar la cuenta de Claude. */
public class LlaveActivity extends Activity {
    private final Handler reloj = new Handler(Looper.getMainLooper());
    private Bitmap qr;

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inScaled = false;  // cada cuadrito debe quedar nitido para que la camara lo lea
        qr = BitmapFactory.decodeResource(getResources(), R.drawable.qr_llave, o);
        WindowManager.LayoutParams p = getWindow().getAttributes();
        p.screenBrightness = 1f;
        getWindow().setAttributes(p);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        setContentView(new View(this) {
            @Override
            protected void onDraw(Canvas c) {
                c.drawColor(Lienzo.FONDO);
                c.scale(getWidth() / 450f, getWidth() / 450f);
                Lienzo.texto(c, "Conecta tu cuenta", 64, 30, Lienzo.CREMA);
                Paint pintura = new Paint();
                pintura.setFilterBitmap(false);
                float lado = 300;
                c.drawBitmap(qr, null, new RectF(225 - lado / 2, 82, 225 + lado / 2, 82 + lado), pintura);
                Lienzo.texto(c, "Escanéalo con tu celular", 420, 25, Lienzo.GRIS);
            }
        });
        reloj.postDelayed(this::finish, 3 * 60 * 1000);  // no se queda con la pantalla prendida
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        reloj.removeCallbacksAndMessages(null);
    }
}

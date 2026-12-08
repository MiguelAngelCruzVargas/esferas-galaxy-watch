package mx.local.herramientas;

import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.RectF;
import android.os.VibrationAttributes;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.content.Context;

/** Dibujos y vibracion que comparten las tres apps. Coordenadas sobre una pantalla de 450. */
final class Lienzo {
    static final int CORAL = 0xFFD97757, CREMA = 0xFFF0EEE6, GRIS = 0xFF8C877D, FONDO = 0xFF141413;

    static void texto(Canvas c, String s, float y, float tam, int color) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        p.setColor(color);
        p.setTextSize(tam);
        p.setTextAlign(Paint.Align.CENTER);
        p.setFakeBoldText(tam > 40);
        c.drawText(s, 225, y, p);
    }

    static void pildora(Canvas c, float x, float y, float ancho, float alto, int relleno, int borde) {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        RectF r = new RectF(x, y, x + ancho, y + alto);
        p.setColor(relleno);
        c.drawRoundRect(r, alto / 2, alto / 2, p);
        p.setStyle(Paint.Style.STROKE);
        p.setStrokeWidth(4);
        p.setColor(borde);
        c.drawRoundRect(r, alto / 2, alto / 2, p);
    }

    /** La mascota; "paso" alterna las patas y "cerrados" los ojos. */
    static void mascota(Canvas c, float x, float y, int color, int paso, boolean cerrados) {
        Paint p = new Paint();
        p.setColor(color);
        c.drawRect(x + 20, y + 6, x + 100, y + 60, p);
        c.drawRect(x + 4, y + 28, x + 20, y + 44, p);
        c.drawRect(x + 100, y + 28, x + 116, y + 44, p);
        int[] patas = {26, 42, 70, 86};
        for (int i = 0; i < 4; i++) {
            c.drawRect(x + patas[i], y + 60, x + patas[i] + 8, y + ((i + paso) % 2 == 0 ? 78 : 71), p);
        }
        p.setColor(FONDO);
        for (int ox : new int[]{36, 76}) {
            c.drawRect(x + ox, y + (cerrados ? 26 : 18), x + ox + 8, y + (cerrados ? 29 : 34), p);
        }
    }

    static void vibrar(Context ctx, long... patron) {
        Vibrator v = ctx.getSystemService(Vibrator.class);
        v.vibrate(VibrationEffect.createWaveform(patron, -1),
                VibrationAttributes.createForUsage(VibrationAttributes.USAGE_ALARM));
    }
}

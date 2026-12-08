package mx.local.herramientas;

import android.net.Network;

import org.json.JSONObject;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

final class Red {
    /** Manda una pregunta de platica a la PC y espera la respuesta. */
    static String preguntar(Network red, String texto) throws Exception {
        URL url = new URL("http://" + Config.HOST + ":" + Config.PUERTO + "/preguntar");
        HttpURLConnection con = (HttpURLConnection) (red == null ? url.openConnection() : red.openConnection(url));
        con.setConnectTimeout(6000);
        con.setReadTimeout(95000);
        con.setRequestProperty("X-Clave", Config.CLAVE);
        con.setDoOutput(true);
        try {
            con.getOutputStream().write(new JSONObject().put("texto", texto).toString()
                    .getBytes(StandardCharsets.UTF_8));
            try (InputStream entrada = con.getInputStream()) {
                return new JSONObject(new String(entrada.readAllBytes(), StandardCharsets.UTF_8))
                        .getString("respuesta");
            }
        } finally {
            con.disconnect();
        }
    }

    /** Pregunta a la PC en que va Claude Code. Lanza excepcion si no hay conexion. */
    static JSONObject consultar(Network red) throws Exception {
        URL url = new URL("http://" + Config.HOST + ":" + Config.PUERTO + "/estado");
        HttpURLConnection con = (HttpURLConnection) (red == null ? url.openConnection() : red.openConnection(url));
        con.setConnectTimeout(4000);
        con.setReadTimeout(4000);
        con.setRequestProperty("X-Clave", Config.CLAVE);
        try (InputStream entrada = con.getInputStream()) {
            return new JSONObject(new String(entrada.readAllBytes(), StandardCharsets.UTF_8));
        } finally {
            con.disconnect();
        }
    }
}

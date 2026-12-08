package mx.local.herramientas;

import android.net.Network;

import org.json.JSONObject;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

final class Red {
    private static HttpURLConnection abrir(Network red, String ruta, int espera) throws Exception {
        URL url = new URL("http://" + Config.HOST + ":" + Config.PUERTO + ruta);
        HttpURLConnection con = (HttpURLConnection) (red == null ? url.openConnection() : red.openConnection(url));
        con.setConnectTimeout(6000);
        con.setReadTimeout(espera);
        con.setRequestProperty("X-Clave", Config.CLAVE);
        return con;
    }

    private static JSONObject leer(HttpURLConnection con) throws Exception {
        try (InputStream entrada = con.getInputStream()) {
            return new JSONObject(new String(entrada.readAllBytes(), StandardCharsets.UTF_8));
        }
    }

    private static JSONObject mandar(Network red, String ruta, byte[] cuerpo) throws Exception {
        HttpURLConnection con = abrir(red, ruta, 110000);
        con.setDoOutput(true);
        try {
            con.getOutputStream().write(cuerpo);
            return leer(con);
        } finally {
            con.disconnect();
        }
    }

    /** Pregunta escrita. Devuelve "texto" y "respuesta". */
    static JSONObject preguntar(Network red, String texto) throws Exception {
        return mandar(red, "/preguntar", new JSONObject().put("texto", texto).toString()
                .getBytes(StandardCharsets.UTF_8));
    }

    /** Pregunta dictada: la PC la transcribe y contesta. */
    static JSONObject voz(Network red, byte[] audio) throws Exception {
        return mandar(red, "/voz", audio);
    }

    /** La PC no contesta hasta que algo termina o te necesita (o pasan 4 minutos). */
    static JSONObject esperar(Network red, double desde) throws Exception {
        HttpURLConnection con = abrir(red, "/esperar?desde=" + desde, 270000);
        try {
            return leer(con);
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

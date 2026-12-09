package mx.local.herramientas;

import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.NetworkRequest;

import org.json.JSONObject;

import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;

final class Red {
    /** Con servidor en internet sirve cualquier conexion (hasta la del celular); en casa, solo el Wi-Fi. */
    static NetworkRequest pedido() {
        NetworkRequest.Builder b = new NetworkRequest.Builder();
        if (Config.BASE.startsWith("https://")) b.addCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET);
        else b.addTransportType(NetworkCapabilities.TRANSPORT_WIFI);
        return b.build();
    }

    private static HttpURLConnection abrir(Network red, String ruta, int espera) throws Exception {
        URL url = new URL(Config.BASE + ruta);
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

    /** Deja el paquete cifrado para vincular una PC nueva. */
    static boolean ofrecerVinculo(Network red, JSONObject paquete) throws Exception {
        return mandar(red, "/vincular/ofrecer", paquete.toString().getBytes(StandardCharsets.UTF_8)).optBoolean("ok");
    }

    static boolean vinculoReclamado(Network red) throws Exception {
        HttpURLConnection con = abrir(red, "/vincular/estado", 8000);
        try {
            return leer(con).optBoolean("reclamada");
        } finally {
            con.disconnect();
        }
    }

    /** PCs vinculadas y si la cuenta de Claude esta conectada en el servidor. */
    static JSONObject pcs(Network red) throws Exception {
        HttpURLConnection con = abrir(red, "/pcs", 10000);
        try {
            return leer(con);
        } finally {
            con.disconnect();
        }
    }

    /** Quita una PC vinculada: su clave deja de servir. */
    static boolean quitarPc(Network red, String id) throws Exception {
        return mandar(red, "/pcs/quitar", new JSONObject().put("id", id).toString()
                .getBytes(StandardCharsets.UTF_8)).optBoolean("ok");
    }

    /** Borra la llave de Claude del servidor. */
    static boolean salirClaude(Network red) throws Exception {
        return mandar(red, "/llave/salir", "{}".getBytes(StandardCharsets.UTF_8)).optBoolean("ok");
    }

    /** Contesta si/no a un permiso de Claude Code. */
    static boolean responder(Network red, String id, String decision, String firma) throws Exception {
        return mandar(red, "/responder", new JSONObject().put("id", id).put("decision", decision)
                .put("firma", firma).toString().getBytes(StandardCharsets.UTF_8)).optBoolean("ok");
    }

    /** La frase para la caratula. */
    static JSONObject cara(Network red) throws Exception {
        HttpURLConnection con = abrir(red, "/cara", 15000);
        try {
            return leer(con);
        } finally {
            con.disconnect();
        }
    }

    /** Pregunta a la PC en que va Claude Code. Lanza excepcion si no hay conexion. */
    static JSONObject consultar(Network red) throws Exception {
        URL url = new URL(Config.BASE + "/estado?mirando=1");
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

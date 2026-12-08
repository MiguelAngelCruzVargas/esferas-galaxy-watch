# esferas-galaxy-watch

Ajustes y apps propias para un Galaxy Watch4 y un Watch7 (Wear OS), instalados por ADB sin root.

| Carpeta | Que es |
|---|---|
| `esfera/` | Menu de apps en esfera, que sale en lugar del de Samsung (servicio de accesibilidad) |
| `caratula*/` | Caratulas Neon, Claude, Gemini, ChatGPT, Ajolote y dos de dragon (Watch Face Format) |
| `dragon.py`, `dragonpix.py` | Generan el dragon realista y el pixelado (`disenos.py`: seis estilos de hora; `escenas.py`: cielos y fuego) |
| `vida.py` | Animaciones de Claude, ChatGPT y Gemini: avisos, carga y poca pila |
| `herramientas/` | Apps Claude (en que va y avisos), Preguntar a Claude (por voz), Enfoque y Contador |
| `claude-reloj/` | Programa de la PC: avisa en que va Claude Code y contesta preguntas, sin herramientas. La voz se transcribe en la PC con faster-whisper (modelo `small` ya descargado) |
| `limpiar.ps1`, `restaurar.ps1` | Quitar y devolver apps de sistema |
| `REPONER.bat` | Volver a poner todo en un reloj restablecido |

## Compilar

Cada app tiene su `compilar.ps1` (Android SDK 34, build-tools 35 y el JDK de Android Studio, sin Gradle).
Compila primero `esfera/`, que crea la firma local que usan las demas.
La clave del servidor se genera sola y no esta en el repositorio.

Las instrucciones de uso estan en `LEEME.txt`.

## Avisos

Proyecto personal, no oficial. Claude, ChatGPT, Gemini, Samsung y Galaxy son marcas de sus duenos.
La caratula de Claude usa la fuente [JetBrains Mono](https://github.com/JetBrains/JetBrainsMono) (licencia OFL 1.1).
Las fuentes de los dragones estan acreditadas en `fuentes/CREDITOS.md`. Las fotos del dragon se generaron con Gemini.

# esferas-galaxy-watch

Ajustes y apps propias para un Galaxy Watch4 y un Watch7 (Wear OS), instalados por ADB sin root.

| Carpeta | Que es |
|---|---|
| `esfera/` | Menu de apps en esfera, que sale en lugar del de Samsung (servicio de accesibilidad) |
| `caratula*/` | Caratulas Neon, Claude, Gemini y ChatGPT (Watch Face Format) |
| `herramientas/` | Apps Claude (avisos), Preguntar a Claude, Enfoque y Contador |
| `claude-reloj/` | Programa de la PC: avisa en que va Claude Code y contesta preguntas, sin herramientas |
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

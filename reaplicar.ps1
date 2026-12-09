# Repone TODO en un reloj (por ejemplo, despues de restablecerlo al cambiar de celular).
# Antes: activar Depuracion inalambrica en el reloj y vincularlo con adb pair.
# Uso: ./reaplicar.ps1 -Serial IP:puerto
param([Parameter(Mandatory)][string]$Serial)
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
$raiz = $PSScriptRoot

$modelo = "$(& $adb -s $Serial shell getprop ro.product.model)".Trim()
if (-not $modelo) { throw "No hay conexion con $Serial" }
"Reloj: $modelo"

if ($modelo -eq 'SM-R860') {
  # Watch4: tambien se bloquea la actualizacion a One UI 8
  & "$raiz\limpiar.ps1" -Serial $Serial -Borrar -Conservar com.samsung.android.gallery.watch
} else {
  # Watch7: conserva actualizaciones, Gemini y Galeria (para la caratula Mi foto)
  & "$raiz\limpiar.ps1" -Serial $Serial -Borrar -ConActualizaciones `
    -Conservar com.google.android.wearable.assistant, com.samsung.android.gallery.watch
  & $adb -s $Serial shell settings put global ambient_enabled 0
}

foreach ($apk in 'esfera\esfera.apk', 'caratula\caratula.apk', 'caratula-gemini\caratula.apk',
                 'caratula-chatgpt\caratula.apk', 'caratula-dragon\caratula.apk', 'caratula-dragonpix\caratula.apk',
                 'caratula-ajolote\caratula.apk', 'caratula-claude\caratula.apk') {
  "${apk}: $((& $adb -s $Serial install -r "$raiz\$apk")[-1])"
}

# Apps Claude, Enfoque y Contador. Se recompilan por si cambio la IP de la PC.
try { & "$raiz\herramientas\compilar.ps1" | Out-Null } catch { "No se pudo recompilar, se usa la ya guardada: $_" }
"herramientas: $((& $adb -s $Serial install -r "$raiz\herramientas\herramientas.apk")[-1])"
# SYSTEM_ALERT_WINDOW: sin el, Android no deja que el Si / No se abra solo cuando llega un permiso
& $adb -s $Serial shell "pm grant mx.local.herramientas android.permission.POST_NOTIFICATIONS; appops set mx.local.herramientas SYSTEM_ALERT_WINDOW allow; cmd deviceidle whitelist +mx.local.herramientas"

# Que no regrese solo a la caratula, y doble clic para abrir Esfera
& $adb -s $Serial shell "settings put global setting_show_last_app_within_time 3600; settings put global wear_activity_auto_resume_timeout_ms 3600000; settings put global setting_home_key_double_press mx.local.esfera/mx.local.esfera.MainActivity"
# Esfera reemplaza al menu de Samsung (para quitarlo: settings delete secure enabled_accessibility_services)
& $adb -s $Serial shell "settings put secure enabled_accessibility_services mx.local.esfera/mx.local.esfera.MenuService; settings put secure accessibility_enabled 1"

# Poner cada caratula una vez para que quede en el carrusel; la de Claude al final
foreach ($c in 'caratula', 'caratulagemini', 'caratulagpt', 'caratuladragon', 'caratuladragonpix', 'caratulaajolote', 'caratulaclaude') {
  & $adb -s $Serial shell "input keyevent KEYCODE_WAKEUP; am broadcast -a com.google.android.wearable.app.DEBUG_SURFACE --es operation set-watchface --es watchFaceId mx.local.$c"
  Start-Sleep -Seconds 6
}
"Listo."

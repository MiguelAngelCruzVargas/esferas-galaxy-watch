# Galaxy Watch4 / Watch7: quita apps de forma reversible (restaurar.ps1 las devuelve).
# -Borrar las desinstala para el usuario en vez de solo desactivarlas.
# Uso: ./limpiar.ps1 -Serial IP:puerto
# -ConActualizaciones deja activo el actualizador del sistema (recomendado en el Watch5)
param([Parameter(Mandatory)][string]$Serial, [switch]$ConActualizaciones, [string[]]$Conservar = @(), [switch]$Borrar)
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"

$paquetes = @(
  # demo de tienda, Knox Manage, diagnostico
  'com.google.android.apps.wearable.retailattractloop'
  'com.sds.emm.cloud.knox.samsung'
  'com.sec.android.diagmonagent'
  'com.samsung.android.dqagent'
  # Samsung Global Goals
  'com.samsung.sree'
  'com.samsung.sree.classic'
  'com.samsung.sree.countdown'
  'com.samsung.sree.digital'
  'com.samsung.sree.spin'
  # caratulas de relleno
  'com.samsung.android.watch.watchface.aremoji'
  'com.samsung.android.watch.watchface.bitmoji'
  'com.samsung.android.watch.watchface.animal'
  'com.samsung.android.watch.watchface.endangeredanimal'
  'com.samsung.android.watch.watchface.superfiction'
  'com.samsung.android.watch.watchface.together'
  # apps que no se usan
  'com.samsung.android.bixby.agent'
  'com.samsung.android.bixby.wakeup'
  'com.google.android.wearable.assistant'
  'com.microsoft.office.outlook'
  'com.samsung.android.oneconnect'
  'com.samsung.android.watch.budscontroller'
  'com.google.android.marvin.talkback'
  # poco utiles
  'com.samsung.android.shealthmonitor'
  'com.samsung.android.watch.compass'
  'com.samsung.android.watch.worldclock'
  'com.samsung.android.app.reminder'
  'com.samsung.android.app.find'
  'com.samsung.android.wearable.music'
  'com.samsung.android.gallery.watch'
  # actualizacion automatica del sistema
  'com.wssyncmldm'
  'com.sec.android.soagent'
)

# No tocar la caratula puesta
$activa = (& $adb -s $Serial shell "dumpsys wallpaper | grep mWallpaperComponent") -join ' '
"Caratula activa: $activa"

if ($ConActualizaciones) {
  $paquetes = $paquetes | Where-Object { $_ -notin 'com.wssyncmldm', 'com.sec.android.soagent' }
}

# Solo lo que este instalado en este reloj y no se haya pedido conservar
$instalados = & $adb -s $Serial shell pm list packages | ForEach-Object { $_ -replace '^package:', '' }
$paquetes = $paquetes | Where-Object { $_ -in $instalados -and $_ -notin $Conservar }

foreach ($p in $paquetes) {
  if ($activa -match [regex]::Escape("$p/")) { "OMITIDA (caratula puesta): $p"; continue }
  # El actualizador solo se desactiva, para poder reactivarlo facil
  if ($Borrar -and $p -notin 'com.wssyncmldm', 'com.sec.android.soagent') {
    "$p borrada: $((& $adb -s $Serial shell pm uninstall --user 0 $p 2>&1) -join ' ')"
  } else {
    (& $adb -s $Serial shell pm disable-user --user 0 $p 2>&1) -join ' '
  }
}

foreach ($k in 'window_animation_scale','transition_animation_scale','animator_duration_scale') {
  & $adb -s $Serial shell settings put global $k 0.5
  "$k = $(& $adb -s $Serial shell settings get global $k)"
}

"--- desactivadas ahora ---"
& $adb -s $Serial shell pm list packages -d

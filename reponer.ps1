# Asistente para devolver todo a un reloj restablecido. Se abre con REPONER.bat
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
""
"En el reloj: Ajustes > Acerca del reloj > Informacion de software > toca 5 veces 'Version de software'."
"Luego: Ajustes > Opciones de desarrollador > Depuracion ADB y Depuracion inalambrica."
"El reloj y la PC deben estar en el mismo Wi-Fi. Dejalo en el cargador."
""
"1) En el reloj toca 'Vincular nuevo dispositivo' y copia lo que aparece."
$vincular = (Read-Host "   Direccion IP y puerto de VINCULACION (ej. 192.168.1.50:40111)").Trim()
$codigo = (Read-Host "   Codigo de 6 numeros").Trim()
& $adb pair $vincular $codigo
""
"2) Regresa una pantalla en el reloj. Arriba aparece otra direccion (cambia el puerto)."
$serial = (Read-Host "   Direccion IP y puerto de la pantalla principal").Trim()
& $adb connect $serial
& "$PSScriptRoot\reaplicar.ps1" -Serial $serial
""
"Falta a mano: instalar WhatsApp desde la Play Store del reloj, conectar la cuenta de Claude (Claude > Hablar > QR) y apagar la Depuracion inalambrica."

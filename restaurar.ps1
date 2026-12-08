# Revierte limpiar.ps1: reactiva las apps y regresa las animaciones a 1.0.
# Todo:        ./restaurar.ps1 -Serial IP:puerto
# Solo una:    ./restaurar.ps1 -Serial IP:puerto -Paquete com.wssyncmldm
param([Parameter(Mandatory)][string]$Serial, [string]$Paquete)
$adb = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"

if ($Paquete) { & $adb -s $Serial shell pm enable $Paquete; return }

# Toma la misma lista de limpiar.ps1
$lista = Select-String -Path "$PSScriptRoot\limpiar.ps1" -Pattern "^\s+'(com\.[\w\.]+)'" |
  ForEach-Object { $_.Matches[0].Groups[1].Value }
foreach ($p in $lista) {
  # install-existing recupera las apps de sistema borradas; las que bajaste de la tienda se reinstalan desde ahi
  & $adb -s $Serial shell cmd package install-existing $p
  & $adb -s $Serial shell pm enable $p
}

foreach ($k in 'window_animation_scale','transition_animation_scale','animator_duration_scale') {
  & $adb -s $Serial shell settings put global $k 1.0
}

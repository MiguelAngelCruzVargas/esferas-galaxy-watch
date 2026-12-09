# Compila herramientas.apk. Escribe en Config.java la IP actual de la PC y la clave del servidor.
$ErrorActionPreference = 'Stop'
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
$bt = "$sdk\build-tools\35.0.0"
$jar = "$sdk\platforms\android-34\android.jar"
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
$java = "$env:JAVA_HOME\bin"
Set-Location $PSScriptRoot
function Assert-Ok($paso) { if ($LASTEXITCODE -ne 0) { throw "Fallo: $paso" } }

# Si hay vps.txt (https://...) el reloj le habla a ese servidor; si no, a esta PC por el Wi-Fi
if (Test-Path ..\claude-reloj\vps.txt) {
  $base = (Get-Content ..\claude-reloj\vps.txt -Raw).Trim()
} else {
  $base = "http://" + (Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias 'Wi-Fi').IPAddress + ":8765"
}
# La clave se crea sola la primera vez; no se sube al repositorio
if (-not (Test-Path ..\claude-reloj\clave.txt)) {
  [guid]::NewGuid().ToString('N') | Set-Content -NoNewline ..\claude-reloj\clave.txt
}
$clave = (Get-Content ..\claude-reloj\clave.txt -Raw).Trim()
# Firma de los "si / no": la conocen el reloj y esta PC, nunca el servidor
if (-not (Test-Path ..\claude-reloj\firma.txt)) {
  [System.IO.File]::WriteAllText("$PSScriptRoot\..\claude-reloj\firma.txt", [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N'))
}
$firma = (Get-Content ..\claude-reloj\firma.txt -Raw).Trim()
@"
package mx.local.herramientas;

// Generado por compilar.ps1
final class Config {
    static final String BASE = "$base";
    static final String CLAVE = "$clave";
    static final String FIRMA = "$firma";
}
"@ | Set-Content src\mx\local\herramientas\Config.java
"Servidor: $base"

# Libreria de Google para darle datos a la caratula (se baja una vez; no va en el repositorio)
if (-not (Test-Path libs\wearable.aar)) {
  New-Item -ItemType Directory libs -Force | Out-Null
  Invoke-WebRequest https://dl.google.com/android/maven2/com/google/android/support/wearable/2.9.0/wearable-2.9.0.aar -OutFile libs\wearable.aar
}
$sha = [System.Security.Cryptography.SHA1]::Create().ComputeHash([System.IO.File]::ReadAllBytes("$PSScriptRoot\libs\wearable.aar"))
if ((($sha | ForEach-Object { $_.ToString('x2') }) -join '') -ne '4b3ba4673fa153dafba4b6802a0ededff45b23e4') { throw 'libs\wearable.aar no es el original' }

if (Test-Path build) { Remove-Item build -Recurse -Force }
New-Item -ItemType Directory build\classes, build\dex, build\gen, build\lib | Out-Null
# de la libreria solo se usa la parte de las complicaciones
Push-Location build\lib
& "$java\jar.exe" xf ..\..\libs\wearable.aar classes.jar; Assert-Ok aar
& "$java\jar.exe" xf classes.jar android/support/wearable/complications android/support/wearable/internal/aidl; Assert-Ok classes
& "$java\jar.exe" cf complicaciones.jar android; Assert-Ok recorte
Pop-Location
& python ..\claude-reloj\qr_llave.py; Assert-Ok qr
& "$bt\aapt2.exe" compile --dir res -o build\res.zip; Assert-Ok aapt2-compile
& "$bt\aapt2.exe" link -I $jar --manifest AndroidManifest.xml --java build\gen -o build\base.apk build\res.zip; Assert-Ok aapt2-link
$fuentes = (Get-ChildItem src, build\gen -Recurse -Filter *.java).FullName
& "$java\javac.exe" -encoding UTF-8 --release 11 -classpath "$jar;build\lib\complicaciones.jar" -d build\classes $fuentes; Assert-Ok javac
& "$bt\d8.bat" --release --min-api 33 --lib $jar --output build\dex build\lib\complicaciones.jar (Get-ChildItem build\classes -Recurse -Filter *.class).FullName; Assert-Ok d8
& "$java\jar.exe" uf build\base.apk -C build\dex classes.dex; Assert-Ok jar
& "$bt\zipalign.exe" -f 4 build\base.apk build\alineado.apk; Assert-Ok zipalign
& "$bt\apksigner.bat" sign --ks ..\esfera\firma.keystore --ks-pass pass:android --out herramientas.apk build\alineado.apk; Assert-Ok apksigner
Get-Item herramientas.apk | Select-Object Length

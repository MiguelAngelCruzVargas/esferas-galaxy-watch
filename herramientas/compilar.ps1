# Compila herramientas.apk. Escribe en Config.java la IP actual de la PC y la clave del servidor.
$ErrorActionPreference = 'Stop'
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
$bt = "$sdk\build-tools\35.0.0"
$jar = "$sdk\platforms\android-34\android.jar"
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
$java = "$env:JAVA_HOME\bin"
Set-Location $PSScriptRoot
function Assert-Ok($paso) { if ($LASTEXITCODE -ne 0) { throw "Fallo: $paso" } }

$ip = (Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias 'Wi-Fi').IPAddress
# La clave se crea sola la primera vez; no se sube al repositorio
if (-not (Test-Path ..\claude-reloj\clave.txt)) {
  [guid]::NewGuid().ToString('N') | Set-Content -NoNewline ..\claude-reloj\clave.txt
}
$clave = (Get-Content ..\claude-reloj\clave.txt -Raw).Trim()
@"
package mx.local.herramientas;

// Generado por compilar.ps1
final class Config {
    static final String HOST = "$ip";
    static final int PUERTO = 8765;
    static final String CLAVE = "$clave";
}
"@ | Set-Content src\mx\local\herramientas\Config.java
"PC en $ip"

if (Test-Path build) { Remove-Item build -Recurse -Force }
New-Item -ItemType Directory build\classes, build\dex, build\gen | Out-Null
& "$bt\aapt2.exe" compile --dir res -o build\res.zip; Assert-Ok aapt2-compile
& "$bt\aapt2.exe" link -I $jar --manifest AndroidManifest.xml --java build\gen -o build\base.apk build\res.zip; Assert-Ok aapt2-link
$fuentes = (Get-ChildItem src, build\gen -Recurse -Filter *.java).FullName
& "$java\javac.exe" -encoding UTF-8 --release 11 -classpath $jar -d build\classes $fuentes; Assert-Ok javac
& "$bt\d8.bat" --release --min-api 33 --lib $jar --output build\dex (Get-ChildItem build\classes -Recurse -Filter *.class).FullName; Assert-Ok d8
& "$java\jar.exe" uf build\base.apk -C build\dex classes.dex; Assert-Ok jar
& "$bt\zipalign.exe" -f 4 build\base.apk build\alineado.apk; Assert-Ok zipalign
& "$bt\apksigner.bat" sign --ks ..\esfera\firma.keystore --ks-pass pass:android --out herramientas.apk build\alineado.apk; Assert-Ok apksigner
Get-Item herramientas.apk | Select-Object Length

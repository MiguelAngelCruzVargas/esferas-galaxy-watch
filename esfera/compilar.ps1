# Compila esfera.apk con las herramientas del SDK (sin Gradle ni descargas).
$ErrorActionPreference = 'Stop'
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
$bt = "$sdk\build-tools\35.0.0"
$jar = "$sdk\platforms\android-34\android.jar"
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
$java = "$env:JAVA_HOME\bin"
Set-Location $PSScriptRoot

function Assert-Ok($paso) { if ($LASTEXITCODE -ne 0) { throw "Fallo: $paso" } }

if (Test-Path build) { Remove-Item build -Recurse -Force }
New-Item -ItemType Directory build\classes, build\dex | Out-Null

& "$bt\aapt2.exe" compile --dir res -o build\res.zip; Assert-Ok aapt2-compile
& "$bt\aapt2.exe" link -I $jar --manifest AndroidManifest.xml -o build\base.apk build\res.zip; Assert-Ok aapt2-link
& "$java\javac.exe" -encoding UTF-8 --release 11 -classpath $jar -d build\classes (Get-ChildItem src -Recurse -Filter *.java).FullName; Assert-Ok javac
& "$bt\d8.bat" --release --min-api 30 --lib $jar --output build\dex (Get-ChildItem build\classes -Recurse -Filter *.class).FullName; Assert-Ok d8
& "$java\jar.exe" uf build\base.apk -C build\dex classes.dex; Assert-Ok jar
& "$bt\zipalign.exe" -f 4 build\base.apk build\alineado.apk; Assert-Ok zipalign

# Llave local solo para firmar esta app (guardarla para poder actualizarla despues)
if (-not (Test-Path firma.keystore)) {
  & "$java\keytool.exe" -genkeypair -keystore firma.keystore -storepass android -keypass android -alias esfera -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Esfera"; Assert-Ok keytool
}
& "$bt\apksigner.bat" sign --ks firma.keystore --ks-pass pass:android --out esfera.apk build\alineado.apk; Assert-Ok apksigner
Get-Item esfera.apk | Select-Object FullName, Length

# Compila caratula.apk (solo recursos) y la firma con la misma llave de Esfera.
$ErrorActionPreference = 'Stop'
$sdk = "$env:LOCALAPPDATA\Android\Sdk"
$bt = "$sdk\build-tools\35.0.0"
$jar = "$sdk\platforms\android-34\android.jar"
$env:JAVA_HOME = 'C:\Program Files\Android\Android Studio\jbr'
Set-Location $PSScriptRoot

function Assert-Ok($paso) { if ($LASTEXITCODE -ne 0) { throw "Fallo: $paso" } }

if (Test-Path build) { Remove-Item build -Recurse -Force }
New-Item -ItemType Directory build | Out-Null

& "$bt\aapt2.exe" compile --dir res -o build\res.zip; Assert-Ok aapt2-compile
& "$bt\aapt2.exe" link -I $jar --manifest AndroidManifest.xml -o build\base.apk build\res.zip; Assert-Ok aapt2-link
& "$bt\zipalign.exe" -f 4 build\base.apk build\alineado.apk; Assert-Ok zipalign
& "$bt\apksigner.bat" sign --ks ..\esfera\firma.keystore --ks-pass pass:android --out caratula.apk build\alineado.apk; Assert-Ok apksigner
Get-Item caratula.apk | Select-Object FullName, Length

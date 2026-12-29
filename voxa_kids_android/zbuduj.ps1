# Buduje APK Voxa Kids na Windowsie (bez Gradle/Android Studio).
# Wymaga: ANDROID_HOME (C:\Android), JDK (javac), build-tools 34.0.0, platforms\android-35\android.jar
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

$sdk = if ($env:ANDROID_HOME) { $env:ANDROID_HOME } else { 'C:\Android' }
$bt  = Join-Path $sdk 'build-tools\36.0.0'
$jar = Join-Path $sdk 'platforms\android-35\android.jar'
$aapt = Join-Path $bt 'aapt.exe'
$d8   = Join-Path $bt 'd8.bat'
$zipalign = Join-Path $bt 'zipalign.exe'
$apksigner = Join-Path $bt 'apksigner.bat'

foreach ($p in @($jar,$aapt,$d8,$zipalign,$apksigner)) { if (-not (Test-Path $p)) { throw "Brak narzedzia: $p" } }

$src = 'app\src\main'
$manifest = Join-Path $src 'AndroidManifest.xml'
$ver = (Select-String -Path $manifest -Pattern 'versionName="([^"]*)"' | Select-Object -First 1).Matches[0].Groups[1].Value
$name = "Aquarius_Codex_Voxa_Kids_v.$ver.apk"

$B = Join-Path ([System.IO.Path]::GetTempPath()) ("voxa_build_" + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $B -Force | Out-Null
$cls = Join-Path $B 'cls'; New-Item -ItemType Directory -Path $cls -Force | Out-Null
New-Item -ItemType Directory -Path 'gotowe' -Force | Out-Null

try {
  # 1. javac
  $javaFiles = Get-ChildItem (Join-Path $src 'java') -Recurse -Filter '*.java' | ForEach-Object { $_.FullName }
  & javac -nowarn --release 8 -encoding UTF-8 -cp $jar -d $cls $javaFiles
  if ($LASTEXITCODE -ne 0) { throw 'javac nie powiodl sie' }

  # 2. d8 -> classes.dex
  $classFiles = Get-ChildItem $cls -Recurse -Filter '*.class' | ForEach-Object { $_.FullName }
  $dexOut = Join-Path $B 'dex'; New-Item -ItemType Directory -Path $dexOut -Force | Out-Null
  & $d8 --min-api 24 --output $dexOut @classFiles
  if ($LASTEXITCODE -ne 0) { throw 'd8 nie powiodl sie' }
  $dex = Join-Path $dexOut 'classes.dex'
  if (-not (Test-Path $dex)) { throw 'brak classes.dex' }

  # 3. aapt package (manifest + res + assets)
  $aApk = Join-Path $B 'a.apk'
  & $aapt package -f -M $manifest -S (Join-Path $src 'res') -A (Join-Path $src 'assets') -I $jar -0 arsc -F $aApk
  if ($LASTEXITCODE -ne 0) { throw 'aapt package nie powiodl sie' }

  # 4. aapt add classes.dex
  Push-Location $B
  & $aapt add -k 'a.apk' 'dex\classes.dex' | Out-Null
  Pop-Location
  if ($LASTEXITCODE -ne 0) { throw 'aapt add nie powiodl sie' }

  # 5. zipalign
  $bApk = Join-Path $B 'b.apk'
  & $zipalign -f -p 4 $aApk $bApk
  if ($LASTEXITCODE -ne 0) { throw 'zipalign nie powiodl sie' }

  # 6. klucz
  $ks = 'klucz\voxa.p12'; $haslo = 'klucz\haslo.txt'
  if (-not (Test-Path $haslo)) { throw 'brak klucz\haslo.txt' }
  if (-not (Test-Path $ks)) { throw 'brak klucz\voxa.p12' }

  # 7. apksigner
  $out = Join-Path 'gotowe' $name
  & $apksigner sign --ks $ks --ks-pass "file:$haslo" --min-sdk-version 24 --v1-signing-enabled true --v2-signing-enabled true --out $out $bApk
  if ($LASTEXITCODE -ne 0) { throw 'apksigner nie powiodl sie' }
  Remove-Item "$out.idsig" -ErrorAction SilentlyContinue

  Write-Host "OK: gotowe\$name"
} finally {
  Remove-Item $B -Recurse -Force -ErrorAction SilentlyContinue
}

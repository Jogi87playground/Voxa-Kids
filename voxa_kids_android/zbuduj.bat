@echo off
setlocal EnableExtensions EnableDelayedExpansion

:: Buduje APK Voxa Kids na Windowsie (bez Gradle i Android Studio).
:: Wymaga: JDK (JAVA_HOME lub PATH: javac, jar, keytool) oraz Android SDK (ANDROID_HOME, ANDROID_SDK_ROOT lub C:\Android).

cd /d "%~dp0"

:: --- 0. Konfiguracja sciezek JDK i Android SDK ---
if defined JAVA_HOME set "JAVA_HOME=%JAVA_HOME:"=%"
if defined JAVA_HOME if exist "%JAVA_HOME%\bin\javac.exe" set "PATH=%JAVA_HOME%\bin;%PATH%"

set "SDK="
if defined ANDROID_HOME set "SDK=%ANDROID_HOME:"=%"
if not defined SDK if defined ANDROID_SDK_ROOT set "SDK=%ANDROID_SDK_ROOT:"=%"
if not defined SDK if exist "C:\Android" set "SDK=C:\Android"
if not defined SDK if exist "%LOCALAPPDATA%\Android\Sdk" set "SDK=%LOCALAPPDATA%\Android\Sdk"
if not defined SDK set "SDK=C:\Android"

set "BT=%SDK%\build-tools\36.0.0"
if not exist "%BT%\aapt.exe" (
    for /f "delims=" %%D in ('dir /b /ad /on "%SDK%\build-tools" 2^>nul') do (
        if exist "%SDK%\build-tools\%%D\aapt.exe" set "BT=%SDK%\build-tools\%%D"
    )
)

set "JAR=%SDK%\platforms\android-35\android.jar"
if not exist "%JAR%" (
    for %%A in (36 35 34 33) do (
        if not exist "!JAR!" if exist "%SDK%\platforms\android-%%A\android.jar" (
            set "JAR=%SDK%\platforms\android-%%A\android.jar"
        )
    )
)
if not exist "%JAR%" (
    for /f "delims=" %%P in ('dir /b /ad /on "%SDK%\platforms" 2^>nul') do (
        if exist "%SDK%\platforms\%%P\android.jar" set "JAR=%SDK%\platforms\%%P\android.jar"
    )
)

set "AAPT=%BT%\aapt.exe"
set "D8=%BT%\d8.bat"
set "ZIPALIGN=%BT%\zipalign.exe"
set "APKSIGNER=%BT%\apksigner.bat"

for %%P in ("%JAR%" "%AAPT%" "%D8%" "%ZIPALIGN%" "%APKSIGNER%") do (
    if not exist "%%~P" (
        echo BLAD: Brak narzedzia Android SDK: %%~P
        exit /b 1
    )
)

for %%T in (javac jar keytool) do (
    where %%T >nul 2>nul
    if errorlevel 1 (
        echo BLAD: Brak narzedzia JDK w zmiennej PATH ani JAVA_HOME: %%T
        exit /b 1
    )
)

:: --- Weryfikacja manifestu ---
set "SRC=app\src\main"
set "MANIFEST=%SRC%\AndroidManifest.xml"
if not exist "%MANIFEST%" (
    echo BLAD: Brak pliku %MANIFEST%
    exit /b 1
)

:: --- Katalog tymczasowy i wyjsciowy ---
set "B=%TEMP%\voxa_build_%RANDOM%_%RANDOM%"
set "CLS=%B%\cls"
mkdir "%CLS%" 2>nul
if not exist "%CLS%" (
    echo BLAD: Nie udalo sie utworzyc katalogu tymczasowego: %CLS%
    exit /b 1
)
if not exist "gotowe" mkdir "gotowe"

:: --- Odczyt versionName i minSdkVersion z AndroidManifest.xml ---
set "VER="
set "MIN_SDK="
powershell -NoProfile -Command "$m = [xml](Get-Content -Raw -LiteralPath '%MANIFEST%'); 'VER=' + $m.manifest.versionName; 'MIN_SDK=' + $m.manifest.'uses-sdk'.minSdkVersion" > "%B%\meta.txt"
if errorlevel 1 (
    echo BLAD: Nie udalo sie odczytac danych z %MANIFEST%
    goto :fail
)
for /f "usebackq tokens=1,* delims==" %%K in ("%B%\meta.txt") do (
    if "%%K"=="VER" set "VER=%%L"
    if "%%K"=="MIN_SDK" set "MIN_SDK=%%L"
)
if not defined VER (
    echo BLAD: Nie udalo sie odczytac versionName z %MANIFEST%
    goto :fail
)
if not defined MIN_SDK set "MIN_SDK=24"

set "NAME=Aquarius_Codex_Voxa_Kids_v.%VER%.apk"
echo Budowanie: %NAME% (minSdk %MIN_SDK%)

:: --- 1. Kompilacja zrodel Java (javac) ---
echo [1/7] Kompilacja Java (javac)...
set "ROOT=%CD%"
if not "!ROOT:~-1!"=="\" set "ROOT=!ROOT!\"
for /f "delims=" %%R in ("!ROOT!") do (
    (for /r "%SRC%\java" %%F in (*.java) do (
        set "P=%%F"
        set "P=!P:%%R=!"
        echo "!P:\=/!"
    )) > "%B%\sources.txt"
)

for %%S in ("%B%\sources.txt") do (
    if %%~zS EQU 0 (
        echo BLAD: Nie znaleziono plikow .java w %SRC%\java
        goto :fail
    )
)

javac -nowarn --release 8 -encoding UTF-8 -cp "%JAR%" -d "%CLS%" "@%B%\sources.txt"
if errorlevel 1 (
    echo BLAD: javac nie powiodl sie.
    goto :fail
)

:: --- 2. Konwersja .class -> classes.dex (jar + d8) ---
echo [2/7] Tworzenie classes.dex (d8)...
jar cf "%B%\classes.jar" -C "%CLS%" .
if errorlevel 1 (
    echo BLAD: Pakowanie klas przez jar nie powiodlo sie.
    goto :fail
)

call "%D8%" --min-api %MIN_SDK% --lib "%JAR%" --output "%B%" "%B%\classes.jar"
if errorlevel 1 (
    echo BLAD: d8 nie powiodl sie.
    goto :fail
)
if not exist "%B%\classes.dex" (
    echo BLAD: Brak wygenerowanego pliku classes.dex.
    goto :fail
)

:: --- 3. Pakowanie manifestu, res i assets (aapt package) ---
echo [3/7] Pakowanie zasobow (aapt package)...
if exist "%SRC%\assets" (
    "%AAPT%" package -f -M "%MANIFEST%" -S "%SRC%\res" -A "%SRC%\assets" -I "%JAR%" -0 arsc -F "%B%\a.apk"
) else (
    "%AAPT%" package -f -M "%MANIFEST%" -S "%SRC%\res" -I "%JAR%" -0 arsc -F "%B%\a.apk"
)
if errorlevel 1 (
    echo BLAD: aapt package nie powiodl sie.
    goto :fail
)

:: --- 4. Dodanie classes.dex do APK (aapt add) ---
echo [4/7] Dodawanie classes.dex (aapt add)...
pushd "%B%"
if errorlevel 1 (
    echo BLAD: Nie mozna przejsc do katalogu tymczasowego %B%.
    goto :fail
)
set "AAPT_ERR=0"
for %%D in (classes*.dex) do (
    "%AAPT%" add -k "a.apk" "%%D" >nul
    if errorlevel 1 set "AAPT_ERR=!ERRORLEVEL!"
)
popd
if not "!AAPT_ERR!"=="0" (
    echo BLAD: aapt add nie powiodl sie.
    goto :fail
)

:: --- 5. Wyrownanie APK (zipalign) ---
echo [5/7] Wyrownywanie pliku (zipalign)...
"%ZIPALIGN%" -f -p 4 "%B%\a.apk" "%B%\b.apk"
if errorlevel 1 (
    echo BLAD: zipalign nie powiodl sie.
    goto :fail
)

:: --- 6. Weryfikacja / generowanie klucza podpisu ---
echo [6/7] Sprawdzanie klucza podpisu...
set "KS=klucz\voxa.p12"
set "HASLO=klucz\haslo.txt"

if not exist "%HASLO%" (
    if exist "%KS%" (
        echo BLAD: Istnieje %KS%, ale brakuje %HASLO% z haslem do klucza.
        goto :fail
    )
    if not exist "klucz" mkdir "klucz"
    powershell -NoProfile -Command "$b = New-Object byte[] 24; $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create(); try { $rng.GetBytes($b) } finally { $rng.Dispose() }; $p = [Convert]::ToBase64String($b) -replace '[/+=]',''; [System.IO.File]::WriteAllText((Join-Path (Get-Location).Path 'klucz\haslo.txt'), $p)"
    if not exist "%HASLO%" (
        echo BLAD: Nie udalo sie utworzyc %HASLO%.
        goto :fail
    )
)

if not exist "%KS%" (
    echo Generowanie nowego klucza %KS%...
    keytool -genkeypair -keystore "%KS%" -storetype PKCS12 -storepass:file "%HASLO%" -alias voxa -keyalg RSA -keysize 3072 -validity 12000 -dname "CN=Voxa Kids"
    if errorlevel 1 (
        echo BLAD: keytool nie powiodl sie.
        goto :fail
    )
)

:: --- 7. Podpisywanie i weryfikacja APK (apksigner) ---
echo [7/7] Podpisywanie i weryfikacja APK (apksigner)...
set "OUT=gotowe\%NAME%"
call "%APKSIGNER%" sign --ks "%KS%" --ks-pass "file:%HASLO%" --min-sdk-version %MIN_SDK% --v1-signing-enabled true --v2-signing-enabled true --out "%OUT%" "%B%\b.apk"
if errorlevel 1 (
    echo BLAD: apksigner sign nie powiodl sie.
    goto :fail
)
if exist "%OUT%.idsig" del /f /q "%OUT%.idsig"

call "%APKSIGNER%" verify --min-sdk-version %MIN_SDK% "%OUT%"
if errorlevel 1 (
    echo BLAD: apksigner verify nie powiodl sie.
    goto :fail
)

echo OK: %OUT%
rmdir /s /q "%B%" 2>nul
endlocal
exit /b 0

:fail
if defined B if exist "%B%" rmdir /s /q "%B%" 2>nul
endlocal
exit /b 1

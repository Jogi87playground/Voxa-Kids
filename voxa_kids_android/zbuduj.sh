#!/bin/sh
# Buduje plik do instalacji bez Gradle i Android Studio (Debian/Ubuntu).
# Potrzebne: apt install aapt apksigner zipalign dalvik-exchange default-jdk-headless
# Użycie: ANDROID_JAR=/ścieżka/android.jar ./zbuduj.sh
set -eu
cd "$(dirname "$0")"
: "${ANDROID_JAR:?podaj ścieżkę do android.jar (API 34)}"
SRC=app/src/main; B=$(mktemp -d); trap 'rm -rf "$B"' EXIT
NAME=Aquarius_Codex_Voxa_Kids_v.$(sed -n 's/.*versionName="\([^"]*\)".*/\1/p' $SRC/AndroidManifest.xml).apk
mkdir -p "$B/cls" gotowe
javac -nowarn --release 8 -encoding UTF-8 -cp "$ANDROID_JAR" -d "$B/cls" $SRC/java/pl/aquariuscodex/voxakids/*.java
dalvik-exchange --dex --min-sdk-version=24 --output="$B/classes.dex" "$B/cls"
aapt package -f -M $SRC/AndroidManifest.xml -S $SRC/res -A $SRC/assets -I "$ANDROID_JAR" -0 arsc -F "$B/a.apk"
(cd "$B" && aapt add -k a.apk classes.dex >/dev/null)
zipalign -f -p 4 "$B/a.apk" "$B/b.apk"
# Ten sam klucz przy każdej wersji: dzięki temu aktualizacja nie kasuje danych dziecka.
# Hasło jest w pliku klucz/haslo.txt. Całego folderu „klucz” nie publikuj.
[ -f klucz/haslo.txt ] || { mkdir -p klucz; [ -f klucz/voxa.p12 ] && { echo "brakuje klucz/haslo.txt z hasłem do klucza"; exit 1; }; head -c 24 /dev/urandom | base64 | tr -d '/+=' > klucz/haslo.txt; }
[ -f klucz/voxa.p12 ] || { keytool -genkeypair -keystore klucz/voxa.p12 -storetype PKCS12 -storepass:file klucz/haslo.txt -alias voxa -keyalg RSA -keysize 3072 -validity 12000 -dname "CN=Voxa Kids" 2>/dev/null; }
apksigner sign --ks klucz/voxa.p12 --ks-pass file:klucz/haslo.txt --min-sdk-version 24 --v1-signing-enabled true --v2-signing-enabled true --out "gotowe/$NAME" "$B/b.apk"
rm -f "gotowe/$NAME.idsig"
echo "gotowe/$NAME"

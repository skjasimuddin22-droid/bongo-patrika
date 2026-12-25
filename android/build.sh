#!/bin/bash
# APK বানায়। লাগে: aapt, dalvik-exchange, zipalign, apksigner, android-sdk-platform-23 (Ubuntu প্যাকেজ)
# ব্যবহার: KEYSTORE=... STOREPASS=... ./build.sh out.apk   (চাবি কখনও repo-তে রাখবেন না)
set -euo pipefail
cd "$(dirname "$0")"
J=/usr/lib/android-sdk/platforms/android-23/android.jar
O=$(mktemp -d); trap 'rm -rf "$O"' EXIT
mkdir "$O/gen" "$O/cls"
aapt package -f -m -0 arsc -J "$O/gen" -M AndroidManifest.xml -S res -I "$J" -F "$O/a.apk"
javac -nowarn --release 8 -encoding UTF-8 -classpath "$J" -d "$O/cls" "$O"/gen/in/bongopatrika/app/R.java src/in/bongopatrika/app/*.java
dalvik-exchange --dex --min-sdk-version=23 --output="$O/classes.dex" "$O/cls"
(cd "$O" && aapt add a.apk classes.dex >/dev/null)
zipalign -f 4 "$O/a.apk" "$O/b.apk"
apksigner sign --ks "$KEYSTORE" --ks-pass env:STOREPASS --min-sdk-version 23 --out "$1" "$O/b.apk"
apksigner verify --verbose --min-sdk-version 23 "$1" | head -4

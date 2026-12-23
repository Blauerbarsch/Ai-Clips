#!/usr/bin/env bash
# Installiert, was das eigene Programmfenster unter Linux braucht (GTK 3, WebKitGTK, Video-Codecs).
DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DIR" || exit 1
ok(){ /usr/bin/python3 desktop.py --check 2>/dev/null; }
ok && { echo "Programmfenster ist bereit."; exit 0; }
if command -v apt-get >/dev/null 2>&1; then
  CMD="apt-get install -y python3-gi gir1.2-gtk-3.0 gir1.2-webkit2-4.1 gstreamer1.0-libav gstreamer1.0-plugins-good"
elif command -v dnf >/dev/null 2>&1; then
  CMD="dnf install -y python3-gobject gtk3 webkit2gtk4.1 gstreamer1-plugin-libav gstreamer1-plugins-good"
else
  echo "Bitte GTK 3, WebKitGTK 4.1 und PyGObject über die Paketverwaltung installieren."; exit 1
fi
# In der Distrobox geht sudo ohne Passwort. Sonst wird nur in einem Terminal nachgefragt.
if [ "$(id -u)" = 0 ]; then SUDO=""; elif sudo -n true 2>/dev/null || [ -t 0 ]; then SUDO="sudo"
else echo "Für das eigene Fenster bitte einmal ausführen: sudo $CMD"; exit 1; fi
command -v apt-get >/dev/null 2>&1 && $SUDO apt-get update -qq
$SUDO $CMD
ok && echo "Programmfenster ist bereit." || { echo "Programmfenster nicht verfügbar, AI Clips öffnet im Browser."; exit 1; }

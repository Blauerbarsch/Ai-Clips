#!/usr/bin/env bash
# Legt das Startsymbol „AI Clips“ im App-Menü und auf dem Desktop an (auf dem Host ausführen).
DIR="$(cd "$(dirname "$0")/.." && pwd)"
BOX="${1:-ubuntu}"
if command -v distrobox >/dev/null 2>&1 && [ ! -f /run/.containerenv ]; then
  EXEC="distrobox enter $BOX -- $DIR/start.sh"
else
  EXEC="$DIR/start.sh"
fi
mkdir -p "$HOME/.local/share/applications" "$HOME/.local/share/icons/hicolor/512x512/apps"
cp "$DIR/assets/icon.png" "$HOME/.local/share/icons/hicolor/512x512/apps/ai-clips.png"
cat > "$HOME/.local/share/applications/ai-clips.desktop" <<DESK
[Desktop Entry]
Type=Application
Name=AI Clips
Comment=Reddit-Story-Videos erstellen
Exec=$EXEC
Icon=$HOME/.local/share/icons/hicolor/512x512/apps/ai-clips.png
Terminal=false
Categories=AudioVideo;Video;
StartupNotify=false
StartupWMClass=ai-clips
DESK
chmod +x "$HOME/.local/share/applications/ai-clips.desktop"
DESKTOP="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
if [ -d "$DESKTOP" ]; then
  cp "$HOME/.local/share/applications/ai-clips.desktop" "$DESKTOP/ai-clips.desktop"
  chmod +x "$DESKTOP/ai-clips.desktop"
  command -v gio >/dev/null && gio set "$DESKTOP/ai-clips.desktop" metadata::trusted true 2>/dev/null || true
fi
command -v update-desktop-database >/dev/null && update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
echo "Startsymbol „AI Clips“ angelegt."

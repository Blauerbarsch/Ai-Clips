#!/usr/bin/env bash
# Startet die Oberfläche (falls nicht schon offen) und öffnet das Programmfenster.
# Geht das Fenster nicht, öffnet sich der Browser. Immer im Browser: ./start.sh --browser
DIR="$(cd "$(dirname "$0")" && pwd)"
PORT="${AICLIPS_PORT:-8765}"
URL="http://127.0.0.1:$PORT"
if ! curl -sf -o /dev/null "$URL/api/status"; then
  cd "$DIR"
  if [ -f .tools/env.json ]; then
    eval "$(python3 -c 'import json;e=json.load(open(".tools/env.json"));print("export PATH=\""+e["path"]+":$PATH\"");[print(f"export {k}=\"{v}\"") for k,v in e.items() if k!="path"]')"
  fi
  [ -f "$HOME/.config/ai-clips/api_key" ] && export ANTHROPIC_API_KEY="$(cat "$HOME/.config/ai-clips/api_key")"
  mkdir -p "$DIR/logs"
  nohup .venv/bin/python factory.py ui --port "$PORT" >> "$DIR/logs/ui.log" 2>&1 &
  for i in $(seq 1 40); do curl -sf -o /dev/null "$URL/api/status" && break; sleep 0.5; done
fi
[ "${1:-}" = "--no-browser" ] && exit 0
if [ "${1:-}" != "--browser" ]; then
  cd "$DIR"
  mkdir -p "$DIR/logs" "$DIR/.tools"
  # Nach dem ersten Aktualisieren fehlen evtl. die Fenster-Pakete: einmal automatisch nachholen
  if ! /usr/bin/python3 desktop.py --check && [ ! -f .tools/window-setup ]; then
    touch .tools/window-setup
    bash scripts/setup-window.sh < /dev/null >> "$DIR/logs/window.log" 2>&1
  fi
  /usr/bin/python3 desktop.py --url "$URL" >> "$DIR/logs/window.log" 2>&1
  # 3 = Fenster nicht möglich, 134/139 = Absturz. Nur dann in den Browser ausweichen.
  case $? in 3|134|139) ;; *) exit 0 ;; esac
fi
if command -v distrobox-host-exec >/dev/null 2>&1 && [ -f /run/.containerenv ]; then
  distrobox-host-exec xdg-open "$URL" >/dev/null 2>&1 &
else
  xdg-open "$URL" >/dev/null 2>&1 &
fi

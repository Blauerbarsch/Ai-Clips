#!/usr/bin/env bash
# Startet die Oberfläche (falls nicht schon offen) und öffnet sie im Browser.
DIR="$(cd "$(dirname "$0")" && pwd)"
PORT="${AICLIPS_PORT:-8765}"
URL="http://127.0.0.1:$PORT"
if ! curl -s -o /dev/null "$URL/api/version"; then
  cd "$DIR"
  if [ -f .tools/env.json ]; then
    eval "$(python3 -c 'import json;e=json.load(open(".tools/env.json"));print("export PATH=\""+e["path"]+":$PATH\"");[print(f"export {k}=\"{v}\"") for k,v in e.items() if k!="path"]')"
  fi
  [ -f "$HOME/.config/ai-clips/api_key" ] && export ANTHROPIC_API_KEY="$(cat "$HOME/.config/ai-clips/api_key")"
  mkdir -p "$DIR/logs"
  nohup .venv/bin/python factory.py ui --port "$PORT" >> "$DIR/logs/ui.log" 2>&1 &
  for i in $(seq 1 40); do curl -s -o /dev/null "$URL/api/version" && break; sleep 0.5; done
fi
if [ "${1:-}" != "--no-browser" ]; then
  if command -v distrobox-host-exec >/dev/null 2>&1 && [ -f /run/.containerenv ]; then
    distrobox-host-exec xdg-open "$URL" >/dev/null 2>&1 &
  else
    xdg-open "$URL" >/dev/null 2>&1 &
  fi
fi

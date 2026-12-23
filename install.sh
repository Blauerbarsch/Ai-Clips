#!/usr/bin/env bash
# AI Clips – Einrichtung (einmalig) und Reparatur. Kann beliebig oft laufen, löscht keine Videos/Einstellungen.
# Auf Bazzite/Fedora-Atomic wird automatisch in der Distrobox "ubuntu" gearbeitet (anpassbar: AICLIPS_BOX=name).
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"
BOX="${AICLIPS_BOX:-ubuntu}"

# Vom Host aus? Dann in der Distrobox weitermachen und danach das Startsymbol auf dem Host anlegen.
if [ ! -f /run/.containerenv ] && [ ! -f /.dockerenv ] && command -v distrobox >/dev/null 2>&1; then
  distrobox enter "$BOX" -- bash "$DIR/install.sh" "$@"
  bash "$DIR/scripts/install-desktop.sh" "$BOX"
  exit 0
fi

cd "$DIR"
mkdir -p .tools
log(){ printf '\n\033[1;36m== %s\033[0m\n' "$*"; }

log "Node.js"
NODE_DIR="$DIR/.tools/node"
need_node=1
if command -v node >/dev/null 2>&1 && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 20 ]; then need_node=0; fi
if [ $need_node = 1 ] && [ ! -x "$NODE_DIR/bin/node" ]; then
  V=v22.12.0
  curl -fL "https://nodejs.org/dist/$V/node-$V-linux-x64.tar.xz" -o .tools/node.tar.xz
  rm -rf "$NODE_DIR" && mkdir -p "$NODE_DIR"
  tar -xJf .tools/node.tar.xz -C "$NODE_DIR" --strip-components=1 && rm .tools/node.tar.xz
fi
[ -x "$NODE_DIR/bin/node" ] && export PATH="$NODE_DIR/bin:$PATH"
node -v

log "Python-Umgebung (.venv)"
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi
[ -x .venv/bin/python ] || uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt

log "Stimmen-Modelle"
mkdir -p models/piper
OLD="$HOME/reddit-video-factory/models"
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  if [ ! -s "models/$f" ]; then
    if [ -s "$OLD/$f" ]; then cp "$OLD/$f" "models/$f"
    else curl -fL -o "models/$f" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f"; fi
  fi
done
.venv/bin/python -m rvf.tts models || echo "Hinweis: Deutsche Stimmen konnten nicht geladen werden, das Programm lädt sie im Bereich Stile & Sounds per Klick."

log "2D-Comic-Renderer (Remotion) und Low-Poly-Renderer"
(cd cartoon && npm install --no-audit --no-fund && npx remotion browser ensure)
(cd lowpoly && npm install --no-audit --no-fund)
CHROME="$(find "$DIR/cartoon/node_modules/.remotion" -type f -name 'chrome-headless-shell' 2>/dev/null | head -1 || true)"

# Umgebung für Startskript und ComfyUI-Nodes
python3 - "$DIR" "$NODE_DIR" "$CHROME" <<'PY'
import json, sys
d, node, chrome = sys.argv[1:4]
json.dump({"path": node + "/bin", "CHROME_PATH": chrome, "REMOTION_CHROME": chrome}, open(d + "/.tools/env.json", "w"))
PY

log "Eigene Einstellungen"
if [ ! -f config.local.yaml ]; then
  cat > config.local.yaml <<'YAML'
# Eigene Einstellungen. Diese Datei wird beim Aktualisieren NIE überschrieben.
# Alles hier überschreibt die gleichnamigen Werte aus config.yaml, z. B.:
# global:
#   render_concurrency: 8
# profiles:
#   hfy:
#     voice: {engine: kokoro, voice: am_michael, speed: 1.1}
YAML
fi

log "Eigenes Programmfenster"
bash scripts/setup-window.sh || true

log "ComfyUI-Nodes"
if [ -d "$HOME/ComfyUI/custom_nodes" ]; then
  ln -sfn "$DIR/comfyui_nodes" "$HOME/ComfyUI/custom_nodes/ai_clips"
  rm -f "$HOME/ComfyUI/custom_nodes/reddit_story_video" 2>/dev/null || true
  mkdir -p "$HOME/ComfyUI/user/default/workflows"
  cp workflows/comfyui_story_workflow.json "$HOME/ComfyUI/user/default/workflows/AI Clips Story.json"
  echo "Eingerichtet. ComfyUI neu starten, Workflow „AI Clips Story“ öffnen."
else
  echo "Kein ~/ComfyUI gefunden – übersprungen."
fi

log "Git-Anmeldung für den Aktualisieren-Knopf"
# Privates Repo: in der Distrobox die gh-Anmeldung des Hosts mitbenutzen (kein neues Token).
if [ -f /run/.containerenv ] && command -v distrobox-host-exec >/dev/null 2>&1 \
   && distrobox-host-exec gh auth status >/dev/null 2>&1; then
  git -C "$DIR" config credential.helper '!distrobox-host-exec gh auth git-credential'
elif command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
  git -C "$DIR" config credential.helper '!gh auth git-credential'
fi

chmod +x start.sh scripts/*.sh
command -v ffmpeg >/dev/null 2>&1 || echo "Hinweis: ffmpeg fehlt (nur für Low-Poly/Diorama nötig): sudo apt install ffmpeg bzw. sudo dnf install ffmpeg"
# Ohne Distrobox (normales Linux): Startsymbol direkt anlegen
if [ ! -f /run/.containerenv ] && [ ! -f /.dockerenv ]; then bash "$DIR/scripts/install-desktop.sh"; fi
log "Fertig"
echo "Start: Symbol „AI Clips“ im App-Menü/Desktop oder ./start.sh"

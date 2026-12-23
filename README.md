# AI Clips

Erzeugt am Fließband Story-Videos (Instagram Reels / TikTok / Shorts) aus Reddit-Posts oder eigenen Texten:
KI-Stimme (Kokoro, lokal), animierte Szenen, Untertitel, Soundeffekte, Schnitt.

**Looks:** `cartoon` = 2D-Comic im Sticker-Stil (Standard, Remotion), `lowpoly` = einfache 3D-Figuren, `diorama` = KI-Bilder über ComfyUI.

## Installation (Bazzite mit Ubuntu-Distrobox)
```bash
git clone https://github.com/blauerbarsch/ai-clips ~/ai-clips
~/ai-clips/install.sh
```
Das Skript läuft vom Host aus automatisch in der Distrobox `ubuntu` (andere: `AICLIPS_BOX=name ./install.sh`).
Es installiert Node.js und Python-Pakete in den Programmordner, holt die Stimmen-Modelle (übernimmt sie aus
`~/reddit-video-factory`, falls vorhanden), richtet die ComfyUI-Nodes ein und legt das Symbol **AI Clips**
im App-Menü und auf dem Desktop an. Nichts davon braucht `sudo`.

## Benutzen
- **Symbol „AI Clips“** anklicken: Die Oberfläche startet und öffnet sich im Browser (http://127.0.0.1:8765).
- **⟳ Aktualisieren** (oben rechts): holt die neueste Version aus diesem Repo und startet neu.
  `config.local.yaml`, `output/`, `cache/`, `models/` und die Datenbank bleiben dabei unverändert.
- **ComfyUI:** ComfyUI neu starten, Workflow **AI Clips Story** öffnen. Gerendert wird im Python von AI Clips,
  fertige Videos landen in `ComfyUI/output/story_videos/`.
- **Eigene Einstellungen** gehören in `config.local.yaml` (überschreibt `config.yaml`).

### Claude (optional, empfohlen)
Story aus Prompt schreiben und gute Szenenpläne brauchen einen Anthropic-API-Schlüssel (wenige Cent pro Video).
Schlüssel in `~/.config/ai-clips/api_key` speichern. Ohne Schlüssel rendert AI Clips eigene Texte mit einem
einfacheren Szenenplan.

## Details zum Diorama-Look
Jede Story spielt in einer handgebauten Miniatur-Welt mit schlichten Figuren (runde Köpfe, Punktaugen).
Pro Szene (alle 4–7 s) erzeugt die Pipeline:
1. **Szenenplan** – Claude liest die Story, legt die Figuren einmal fest (gleiches Aussehen in jeder Szene)
   und schreibt pro Szene einen Bild- und einen Bewegungs-Prompt
2. **Szenenbild** – Flux schnell in deinem ComfyUI (wenige Sekunden pro Bild auf einer 4080 Super)
3. **Echte Bewegung** – Wan 2.2 macht aus dem Bild einen 4-s-Clip (Figuren und Kamera bewegen sich)
4. **Schnitt** – Clips werden exakt auf die Sätze der KI-Stimme getaktet, darüber Titelkarte + kinetische Untertitel

Jede Nische hat ihre eigene Lichtstimmung (`scene_light` in `config.yaml`).

| Profil | Subreddits | Licht | Stimme |
|---|---|---|---|
| hfy | HFY, humansarespaceorcs, WritingPrompts | Cyan, Weltraum | am_michael |
| revenge | ProRevenge, MaliciousCompliance, pettyrevenge, NuclearRevenge | Rot, Glut | am_adam |
| drama | AmItheAsshole, AITAH, BestofRedditorUpdates, TrueOffMyChest | Gold-Rosa | af_heart |
| creepy | LetsNotMeet, creepyencounters, Glitch_in_the_Matrix, Thetruthishere | Violett, Nebel | bm_lewis |
| worklife | TalesFromTechSupport, TalesFromRetail, talesfromthefrontdesk, entitledparents, ChoosingBeggars | Neon-Grün, Büro | am_puck |
| tifu | tifu, confession, offmychest | Orange, Sonnenuntergang | af_bella |

### Bewegungs-Modi (`visual_mode` pro Profil)
- `ai_video` – jede Szene echte Wan-Bewegung (Standard, sieht am besten aus, braucht die meiste GPU-Zeit)
- `hybrid` – nur die erste Szene (Hook) mit Wan, Rest Bild + Kamerafahrt (viel schneller)
- `camera` – nur Bilder + Kamerafahrten (am schnellsten)

### Kosten pro Video
- Bilder + Bewegung: 0 € (läuft auf deiner GPU)
- Szenenplan mit Claude: wenige Cent pro Story
- Stimme: 0 € (Kokoro lokal)

## Kommandozeile (fortgeschritten)
```bash
sudo apt install ffmpeg                      # falls noch nicht vorhanden
export REDDIT_CLIENT_ID=...  REDDIT_CLIENT_SECRET=...   # kostenlose "script"-App: reddit.com/prefs/apps
ant auth login                               # für den Szenenplan (oder ANTHROPIC_API_KEY setzen)
```

### ComfyUI vorbereiten (RTX 4080 Super)
Diese Modelle nach `ComfyUI/models/` legen:

| Ordner | Datei | Quelle (Hugging Face) |
|---|---|---|
| checkpoints | flux1-schnell-fp8.safetensors | Comfy-Org/flux1-schnell |
| diffusion_models | wan2.2_ti2v_5B_fp16.safetensors | Comfy-Org/Wan_2.2_ComfyUI_Repackaged |
| text_encoders | umt5_xxl_fp8_e4m3fn_scaled.safetensors | Comfy-Org/Wan_2.2_ComfyUI_Repackaged |
| vae | wan2.2_vae.safetensors | Comfy-Org/Wan_2.2_ComfyUI_Repackaged |

ComfyUI starten (`python main.py --listen 127.0.0.1 --port 8188`). Läuft ComfyUI woanders: `export COMFY_URL=http://host:8188`.
Die Workflows liegen in `workflows/`. Eigenen Workflow nutzen: in ComfyUI „Export (API)“, Eingaben durch
`%PROMPT%`, `%IMAGE%`, `%SEED%`, `%WIDTH%`, `%HEIGHT%`, `%LENGTH%`, `%STEPS%` ersetzen und den Pfad in `config.yaml` eintragen.
Tempo/Qualität der Clips: `video_width`, `video_height`, `video_frames`, `video_steps` in `config.yaml`.

## Kommandozeile
```bash
python factory.py fetch                      # alle Profile: neue Storys in die Queue
python factory.py produce --count 3          # je Profil 3 Videos rendern (+ --preview für Standbilder)
python factory.py run --count 2              # beides, ideal für einen täglichen Cronjob
python factory.py add --profile hfy --file story.txt --author name --subreddit HFY   # eigene Story
python factory.py stats                      # Queue-Überblick
```
Ausgabe: `output/<profil>/<datum>/<id>[_pN].mp4` + `.txt` mit fertiger Caption (Credit + Hashtags).
Lange Storys werden automatisch in Parts (max. 85 s) geteilt, mit "Follow for part 2"-Banner.

Szenenpläne, Bilder und Clips werden in `cache/` gespeichert, ein erneuter Lauf geht schnell.

## Optionen
- **Alter Grafik-Look** ohne KI-Bilder: `visual` im Profil entfernen (dann gilt `theme`)
- **Musik**: mp3s in den `music:`-Ordner des Profils legen (Lautstärke `music_volume`)
- **ElevenLabs-Stimme**: `voice: {engine: elevenlabs, voice: <voice_id>}` + `ELEVENLABS_API_KEY`
- **Deutsch**: Piper-Stimme `de_DE-thorsten-high`, Profil `de_geschichten` (Texte per `add` importieren)

## Hinweise
- Reddit-Texte gehören ihren Autoren: Credit steht automatisch in der Caption; r/nosleep ist bewusst
  nicht drin, weil dort Weiterverwendung ohne Erlaubnis verboten ist.
- Schimpfwörter werden für Instagram automatisch entschärft (`soften: false` pro Profil schaltet das ab).
- Bei Instagram das Label "Mit KI erstellt" setzen (KI-Stimme).

## Eigene Prompts

### A) Direkt in ComfyUI
```bash
ln -s ~/reddit-video-factory/comfyui_nodes ~/ComfyUI/custom_nodes/reddit_story_video
~/ComfyUI/venv/bin/pip install -r ~/reddit-video-factory/requirements.txt   # bzw. das Python deines ComfyUI
cd ~/reddit-video-factory/lowpoly && npm install                            # three.js + Renderer (Node.js nötig)
```
ComfyUI neu starten und `workflows/comfyui_story_workflow.json` per Drag & Drop laden. Drei Nodes:
- **📝 Story Prompt** – Prompt-Fenster, Modus (KI schreibt Story / fertiger eigener Text), Sekunden pro Part, Anzahl Parts
- **⚙️ Video-Einstellungen** – Profil, Format (9:16, 4:5, 1:1, 16:9), Auflösung (720p/1080p/1440p), Stimme, Tempo, Untertitel
- **🎬 Story-Video rendern** – rendert und zeigt die Videos; optional die Story im Feld von Hand korrigieren.
  Fertige Videos landen in `ComfyUI/output/story_videos/`.

### B) Im Browser
```bash
python factory.py ui        # dann http://127.0.0.1:8765 öffnen
```
Prompt eingeben → „Story schreiben lassen“ → Story bei Bedarf bearbeiten → Einstellungen wählen → „Video rendern“.
Aufträge laufen nacheinander, fertige Videos kannst du direkt ansehen und herunterladen.

Für beides wird für Story und Szenenplan Claude genutzt (`ant auth login` oder `ANTHROPIC_API_KEY`), wenige Cent pro Video.

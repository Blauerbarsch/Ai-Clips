# AI Clips

AI Clips macht aus kurzen Geschichten fertige Hochkant-Videos für Instagram Reels, TikTok und YouTube Shorts.
Du gibst eine Story ein (oder nimmst eine aus der Sammlung), wählst Kanal, Stil und Stimme, und das Programm
erledigt den Rest: Es liest die Story mit einer KI-Stimme vor, plant passende Szenen, animiert Figuren,
setzt Untertitel Wort für Wort, Soundeffekte und Musik und schneidet alles zu einem fertigen MP4 mit
passendem Beschreibungstext. Lange Storys teilt es automatisch in mehrere Parts.

Alles läuft lokal auf deinem Rechner. Die Stimme (Kokoro) und die Animation kosten nichts.
Auch das Sprachmodell, das Storys schreibt, Texte bearbeitet und Szenen plant, läuft lokal (Ollama). Claude ist nur eine freiwillige Option.

## Was das Programm kann
- **Drei Stile:** 2D-Comic (Standard, gezeichnete Sticker-Figuren mit viel Mimik), Low-Poly-3D und Diorama (KI-Bilder über ComfyUI)
- **Story-Quellen:** eigener Text, die eingebaute Story-Sammlung (18 selbst geschriebene Beispiel-Storys mit fertigen Szenenplänen) oder „KI schreibt“ aus einer kurzen Idee
- **Reddit-Seite:** Subreddit, Sortierung und Suche wählen, bei Reddit öffnen, Beitrag einfügen, merken und samt Quelle übernehmen (auch lange Texte)
- **Profile/Kanäle:** hfy, revenge, drama (AITA), creepy, worklife, tifu, jeweils mit eigener Stimme, eigenem Tempo und eigenen Hashtags
- **Formate:** 9:16, 4:5, 1:1, 16:9 in 720p, 1080p oder 1440p
- **Text bearbeiten:** frei nacherzählen, umformulieren, kürzen, verlängern, übersetzen, eigener Wunsch, in Parts teilen und von Hand ändern, auch bei Texten mit mehreren tausend Wörtern
- **Hörproben** für alle Stimmen, Musik und Soundeffekte, **Stil-Vorschau** mit kurzen Clips
- **Aufträge** laufen nacheinander im Hintergrund, mit Protokoll; **Bibliothek** mit allen fertigen Videos zum Ansehen, Laden und Kopieren der Beschreibung
- **Speicherort wählbar:** eigener Ordner, Laufwerk oder SMB-Freigabe (NAS), mit Schreibtest und freiem Platz
- **Aktualisieren-Knopf:** holt die neueste Version aus diesem Repo; Videos und eigene Einstellungen bleiben erhalten
- **ComfyUI-Workflow** „AI Clips Story“ mit drei Nodes (Story-Prompt, Einstellungen, Rendern)

## Installation unter Linux
Voraussetzungen: `git` und `curl`. Alles andere (Node.js, Python-Pakete, Browser für den Renderer, Stimmen-Modelle) lädt das Skript in den Programmordner, ohne `sudo`.
```bash
git clone https://github.com/blauerbarsch/ai-clips ~/ai-clips
~/ai-clips/install.sh
```
- Auf **Bazzite/Fedora Atomic** arbeitet das Skript automatisch in der Distrobox `ubuntu` (andere Box: `AICLIPS_BOX=name ./install.sh`).
- Danach gibt es das Symbol **AI Clips** im App-Menü und auf dem Desktop.
- Für Low-Poly und Diorama wird zusätzlich `ffmpeg` gebraucht (`sudo apt install ffmpeg` bzw. `sudo dnf install ffmpeg`).

## Installation unter Windows 10/11 (noch ungetestet)
1. Repo herunterladen: `git clone https://github.com/blauerbarsch/ai-clips` oder auf GitHub „Code → Download ZIP“ und entpacken
   (für den Aktualisieren-Knopf ist der Git-Weg nötig).
2. **`install.bat` doppelklicken.** Das Skript installiert bei Bedarf Git und ffmpeg über `winget`, lädt Node.js,
   Python (über uv), die Stimmen-Modelle und den Renderer in den Programmordner und legt das Symbol
   **AI Clips** auf dem Desktop und im Startmenü an.
3. ComfyUI an einem anderen Ort als `%USERPROFILE%\ComfyUI`? Dann in PowerShell:
   `powershell -ExecutionPolicy Bypass -File install.ps1 -ComfyDir "D:\ComfyUI_windows_portable\ComfyUI"`

## Benutzen
- **Symbol „AI Clips“** anklicken: Die Oberfläche startet im Hintergrund und öffnet sich im Browser (http://127.0.0.1:8765).
- **Erstellen:** Story eingeben oder aus der Sammlung wählen, Stil und Einstellungen wählen, „Video rendern“.
- **Aktualisieren** in der Seitenleiste zeigt mit einer Zahl an, wenn es eine neue Version gibt.
- **ComfyUI:** nach dem Neustart von ComfyUI den Workflow **AI Clips Story** öffnen. Gerendert wird im Python von AI Clips,
  fertige Videos landen in `ComfyUI/output/story_videos/`.
- **Eigene Einstellungen** gehören in `config.local.yaml` (überschreibt `config.yaml` und bleibt beim Aktualisieren erhalten).

### Speicherort und NAS (SMB)
Unter **Einstellungen → Speicherort** wählst du, wohin fertige Videos kopiert werden:
- **Ordner wählen:** jeder Ordner auf dem PC, auch USB-Laufwerke und schon eingebundene Freigaben. Unter Bazzite sieht
  die Distrobox auch später eingebundene Freigaben des Rechners (über `/run/host`).
- **Netzwerk-Freigabe (SMB):** Gerät, Freigabe, Benutzername und Passwort eintragen. AI Clips spricht direkt mit dem NAS,
  einbinden ist nicht nötig. Geht unter Linux und Windows gleich.

Gerendert wird immer lokal, danach wird kopiert. Ist das NAS weg, bleibt das Video im Programmordner, die Oberfläche zeigt
einen Hinweis und AI Clips versucht es alle paar Minuten neu. Vorhandene Dateien werden nie überschrieben.
Einstellungen und Passwort liegen in `~/.config/ai-clips/` (nur für den eigenen Benutzer lesbar, unverschlüsselt), nie im Programmordner.

### Lokales Sprachmodell (Standard)
AI Clips spricht mit [Ollama](https://ollama.com) unter `http://127.0.0.1:11434` und benutzt das Modell `gemma4:12b`
(rund 8 GB, passt in 16 GB Grafikspeicher, kann Deutsch und Englisch). Einmalig laden: `ollama pull gemma4:12b`.
Adresse und Modell stellst du unter **Einstellungen → Sprachmodell** ein. LM Studio, llama.cpp und andere Programme
mit OpenAI-kompatibler Schnittstelle gehen auch, dort muss man das Modell aber selbst entladen.

- AI Clips startet Ollama nicht selbst. Der Punkt unten links zeigt, ob das Modell bereit ist.
- Vor jedem Rendern entlädt AI Clips das eingestellte Modell aus dem Grafikspeicher. Andere Modelle in Ollama bleiben unberührt.
- Während ein Diorama-Video die Grafikkarte braucht, wartet die Textbearbeitung.
- **Ohne Modell** funktionieren eigene Texte (mit einem einfacheren Szenenplan), die Story-Sammlung und das Teilen in Parts weiter.

### Fremde Beiträge verarbeiten
Ein übernommener Reddit-Beitrag startet mit **Frei nacherzählen**: Das Modell notiert nur die Handlung und schreibt
daraus eine neue Geschichte mit neuen Namen, Orten und Sätzen, ohne beim Schreiben das Original zu sehen. Das verringert das
Risiko, ist aber keine rechtliche Garantie. Sicher ist nur die Erlaubnis des Autors.

Für Entwickler: Andere Bereiche der Oberfläche übergeben Texte mit
`window.editText({title, body, source}, {start: true, language: "de", target_words: 300, use: true})`.
Alle Optionen stehen oben in `rvf/text_ui.js`, die Web-Schnittstelle (`/api/llm`, `/api/text/…`) in `rvf/textapi.py`.

### Claude (freiwillig)
Wer möchte, wählt unter **Einstellungen → Sprachmodell** Claude aus und trägt einen Schlüssel von console.anthropic.com ein.
Das kostet wenige Cent pro Video. AI Clips wechselt nie von allein zu Claude.

## Ordner
| Ordner/Datei | Inhalt |
|---|---|
| `output/` | fertige Videos und Beschreibungstexte (dazu der gewählte Speicherort) |
| `config.yaml` / `config.local.yaml` | Profile und Einstellungen / deine eigenen Änderungen |
| `library/` | Story-Sammlung (`build.py` erzeugt `stories.json`) |
| `cartoon/` | 2D-Comic-Renderer (Remotion) |
| `lowpoly/` | Low-Poly-Renderer (three.js) |
| `comfyui_nodes/`, `workflows/` | ComfyUI-Nodes und Workflows |
| `rvf/` | Programmcode (Stimme, Untertitel, Szenenplanung, Oberfläche) |

## Details zum Diorama-Look
Jede Story spielt in einer handgebauten Miniatur-Welt mit schlichten Figuren (runde Köpfe, Punktaugen).
Pro Szene (alle 4–7 s) erzeugt die Pipeline:
1. **Szenenplan** – das Sprachmodell liest die Story, legt die Figuren einmal fest (gleiches Aussehen in jeder Szene)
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
- Szenenplan: 0 € mit dem lokalen Modell, mit Claude wenige Cent pro Story
- Stimme: 0 € (Kokoro lokal)

## Beiträge von Reddit
Reddit lässt Programme keine Beiträge mehr frei laden: Der Abruf ohne Zugang ist gesperrt, neue Zugänge gibt es
seit dem 31.10.2026 nicht mehr, und die bestehenden enden im März 2027. AI Clips umgeht das nicht. So geht es trotzdem:
1. Seite **Reddit** öffnen, Subreddit und Sortierung wählen, „Bei Reddit öffnen“ klicken.
2. Dort Titel und Text eines Beitrags markieren und kopieren.
3. In AI Clips einfügen. Titel, Text, Autor und Subreddit werden erkannt und lassen sich ändern.
4. „In Erstellen übernehmen“ klicken. Lange Texte werden in Parts geteilt.

Gemerkte Beiträge liegen nur auf deinem Rechner (`stories/reddit.json`).

## ComfyUI einrichten (fortgeschritten)
```bash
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
python factory.py fetch                      # nur mit altem, freigegebenem Reddit-Zugang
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
- Reddit-Texte gehören ihren Autoren: vor dem Veröffentlichen um Erlaubnis fragen. Credit steht automatisch in der Caption; r/nosleep ist bewusst
  nicht drin, weil dort Weiterverwendung ohne Erlaubnis verboten ist.
- Schimpfwörter werden für Instagram automatisch entschärft (`soften: false` pro Profil schaltet das ab).
- Bei Instagram das Label "Mit KI erstellt" setzen (KI-Stimme).

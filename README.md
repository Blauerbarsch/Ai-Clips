# AI Clips

AI Clips macht aus kurzen Geschichten fertige Hochkant-Videos für Reels, TikTok und Shorts: mit KI-Stimme, gezeichneten Figuren,
Untertiteln, Geräuschen und Musik. Alles läuft auf deinem PC und kostet nichts pro Video.

## Installieren unter Windows 10 und 11
1. **[Setup herunterladen](https://github.com/blauerbarsch/ai-clips/releases)**: oben beim neuesten Eintrag die Datei `AI-Clips-Setup-….exe`.
2. Doppelklicken, dann „Weiter“ und „Installieren“. Ein Administrator-Passwort ist nicht nötig.
3. AI Clips startet und zeigt, was noch dazukommt. Das Passende ist schon ausgewählt (mindestens etwa 750 MB): einmal auf **Installieren** klicken. Fertig.

> **Blaue Warnung „Der Computer wurde durch Windows geschützt“?** Das ist normal, weil das Setup keine gekaufte Signatur hat.
> Klick auf **Weitere Informationen**, dann auf **Trotzdem ausführen**.

Deine Videos liegen im Ordner **Videos → AI Clips**. **Aktualisieren** geht mit einem Klick im Programm, **entfernen** über
„Einstellungen → Apps“. Videos bleiben dabei immer erhalten. Das Programm belegt etwa 1,5 GB.

## Installieren unter Linux
Voraussetzungen: `git` und `curl`. Alles andere (Node.js, Python-Pakete, Browser für den Renderer, Stimmen-Modelle) lädt das Skript in den Programmordner, ohne `sudo`.
```bash
git clone https://github.com/blauerbarsch/ai-clips ~/ai-clips
~/ai-clips/install.sh
```
- Auf **Bazzite/Fedora Atomic** arbeitet das Skript automatisch in der Distrobox `ubuntu` (andere Box: `AICLIPS_BOX=name ./install.sh`).
- Danach gibt es das Symbol **AI Clips** im App-Menü und auf dem Desktop.
- Das eigene Fenster braucht GTK 3 und WebKitGTK. `scripts/setup-window.sh` installiert beides (in der Distrobox ohne Passwort, sonst einmal mit `sudo`).

## Was das Programm kann
- **Stil:** 2D-Comic (gezeichnete Sticker-Figuren mit viel Mimik, Comic-Wörtern, Soundeffekten und schnellen Schnitten), Früchte-Drama (sprechende Früchte mit Kleidung in derselben Comic-Welt), Knete und Knete-Früchte (Knetfiguren in gebauten Räumen wie im Trickfilm) oder POV-Comic (alles aus den Augen der Hauptfigur, mit eigenen Händen im Bild). Alle rendern ohne Grafikkarte.
- **Stil Film:** echte 3D-Szenen wie im Trickfilm. Zu jedem Satz wählt das Sprachmodell Ort, Handlung, Kamera und Requisite, Blender rechnet die Bilder, dazu passende Geräusche. Was im Text steht, ist auch zu sehen, und zwar so oft, wie es dort steht: zwölf Puppen sind zwölf Puppen. Wörtliche Rede spricht eine zweite Stimme. Blender lädst du auf der Seite „Einrichtung“ (etwa 560 MB), eine Nvidia-Karte macht es deutlich schneller.
- **Stil Strichmännchen:** runde Köpfe, Strichbeine, bunte Pullis und Räume mit Licht; die Figuren gestikulieren und reden im Takt der Stimme. Am Ende des letzten Parts stimmen die Zuschauer mit A oder B ab.
- **Stil Papierfiguren:** gebastelter Trickfilm aus ausgeschnittenem Papier mit Musterklammern, Papierstruktur und Schnipsel-Schrift. Bewegt sich absichtlich ruckelig wie Legetrick.
- **Stil Schatten-Horror:** schwarze Silhouetten vor einer Lichtquelle, leuchtende Gesichter, Nebel und ein Wandschatten mit Eigenleben. Eigene Gruselmusik und eigene Geräusche.
- **Stil Handpuppen:** Puppentheater in 3D aus Filz, Fell und Wolle mit sechs Puppen, großen Klappmündern und einer Theke im Vordergrund. Die Figuren sind fertig gerechnete Bilder, deshalb braucht der Stil weder Grafikkarte noch Blender.
- **Stil Sprechende Sachen:** Toaster, Milch, Teekanne, Wecker, Kaktus und Senf spielen die Story auf dem Küchentisch nach, mit großen Augen, Gummi-Armen und Handschuhen. Auch hier sind die Figuren fertig gerechnete Bilder, der Stil braucht weder Grafikkarte noch Blender.
- **Stil Comic in 3D:** räumliche Figuren mit dicken Tuschelinien, harten Schatten, Rasterpunkten und verrückten Frisuren, dazu eigene gezeichnete Räume. Fertig gerechnete Bilder, braucht weder Grafikkarte noch Blender.
- **Stil Ballonfiguren:** Leute aus glänzenden Luftballons. Wer wütend wird, bläht sich auf und läuft rot an, wer traurig ist, wird schlaff. Fertig gerechnete Bilder, braucht weder Grafikkarte noch Blender.
- **Stil In dieser Stadt:** Klötzchen-Leute in einer bunten 3D-Stadt mit einer verrückten Regel, wie im Trend „In this town“. Hinten tanzen, staunen oder erschrecken die Leute, und wenn in der Story ein Riesentier vorkommt (Ente, Katze, Baby, Hamster), schläft oder wacht es über den Häusern. Dazu gehören zwei Presets und eigene Storys in der Sammlung.
- **Stil Kinofilm:** Wie aus einem 3D-Trickfilm im Kino, mit großen Augen, echten Haaren, weicher Haut und warmem Filmlicht. Sieben Leute und ein Alien, alle selbst entworfen, dazu Räume mit unscharfem Hintergrund und eine Straße in der Abendsonne.
- **Sci-Fi in allen Stilen:** Brücke, Gang, Maschinenraum, fremder Planet, Weltall und Raumstation, vier Alien-Völker, Roboter, Raumanzüge mit Glashelm, Gegenstände wie Schiff, Konsole und Laser, dazu eigene Geräusche. Spielt eine Story im Weltraum, nimmt der Szenenplan das von selbst. In den Knete-Stilen gibt es eigene Knet-Aliens und einen Knet-Roboter. Beim Früchte-Drama sind die Aliens exotische Früchte und die Roboter Konservendosen.
- **Man sieht, was erzählt wird:** Für Dinge ohne fertige Zeichnung (Fahrrad aus Schlamm, Triebwerk) zeichnet das lokale Bild-Modell
  Flux.1 schnell ein eigenes Bild im Look des Stils, das sich im Video bewegt. Erklärvideos zeigen die Sache selbst statt Figuren.
  Abschalten unter Einstellungen, ComfyUI. Braucht ComfyUI und das Bild-Modell (Seite „Einrichtung“), ohne beides kommen wie früher die Figuren. Gezeichnet wird höchstens etwa 3 Minuten, das Wichtigste zuerst, die Restzeit steht in der Anzeige. Danach sieht sich das Sprachmodell die Bilder an, unkenntliche kommen nicht ins Video.
- **ComfyUI auf Knopfdruck:** Starten und Stoppen in den Einstellungen, mit Anzeige des freien Grafikspeichers. Braucht eine Funktion ComfyUI, startet AI Clips es selbst und beendet es danach wieder.
- **KI-Clips (freiwillig):** Unter „Erstellen → Bewegung“ wählst du **Figuren** (schnell, ohne Grafikkarte), **Gemischt** (der Anfang und die stärksten
  Momente als KI-Clip, 1 bis 10 pro Part) oder **KI-Clips** (jede Szene). Wan 2.2 14B bewegt dafür das Bild der Szene, die Figuren bleiben also die des Stils.
  Die ungefähre Dauer steht vor dem Start da, nach dem ersten Video auf deinem Rechner gemessen. Braucht ComfyUI, eine Nvidia-Karte mit 16 GB, etwa 24 GB freien Arbeitsspeicher und das Modell (etwa 38 GB, Seite „Einrichtung“).
- **Presets:** in „Erstellen“ anklicken, „Video erstellen“, fertig: Das lokale Sprachmodell schreibt die Story. Die Presets sind nach Themen sortiert, Stil und Länge wählst du frei dazu (jedes Preset macht einen Vorschlag). Mehrere nacheinander starten geht, sie stellen sich an. Thema würfeln oder selbst eintippen, eigene Presets speichern, ändern und löschen
- **Skript-Planer:** Seite „Skripte“, ein Klick, und die gewählte KI schreibt viele Texte auf Vorrat, siehe [Texte auf Vorrat](#texte-auf-vorrat)
- **Was wäre, wenn:** lustige Erklärvideos, in denen der Erzähler die Zuschauer mit „du“ anspricht („Was wäre, wenn du im Jahr 1200 eine Pizza backen müsstest?“). Dafür gibt es Dorf und Markt aus früheren Zeiten in allen Stilen
- **Story-Quellen:** Presets, eigener Text, die eingebaute Story-Sammlung (58 selbst geschriebene Storys, jede auf Deutsch und Englisch, viele davon lang genug für mehrere Parts, alle mit fertigem Szenenplan) oder „KI schreibt“ aus einer kurzen Idee
- **Reddit-Seite:** Subreddit, Sortierung und Suche wählen, bei Reddit öffnen, Beitrag einfügen, merken und samt Quelle übernehmen (auch lange Texte)
- **Sprachen:** 50 Sprachen für Story, Stimme, Untertitel (auch kyrillisch, arabisch, indische Schriften, Chinesisch, Japanisch, Koreanisch), „Teil 2“-Hinweis, Hörproben und „Text bearbeiten“. Die Sprache deines Textes wird erkannt. Außer Englisch und einer deutschen Stimme lädst du Stimmen erst per Klick, siehe [Stimmen und Lizenzen](#stimmen-und-lizenzen)
- **Profile/Kanäle:** hfy, revenge, drama (AITA), creepy, worklife, tifu, whatif (Was wäre, wenn), stadt (In dieser Stadt), jeweils mit eigener Stimme, eigenem Tempo und eigenen Hashtags
- **Formate:** 9:16, 4:5, 1:1, 16:9 in 720p, 1080p oder 1440p
- **Text bearbeiten:** frei nacherzählen, umformulieren, kürzen, verlängern, übersetzen, eigener Wunsch, in Parts teilen und von Hand ändern, auch bei Texten mit mehreren tausend Wörtern
- **Hörproben** für alle Stimmen, Musik und Soundeffekte, **Stil-Vorschau** mit kurzen Clips
- **Aufträge** laufen nacheinander im Hintergrund, mit Protokoll; **Bibliothek** mit Vorschaubild zu allen fertigen Videos, zum Ansehen, Laden und Kopieren der Beschreibung
- **Planer mit Kalender:** viele Videos Tage im Voraus einplanen, auch als Serie, mit Uhrzeit und erlaubten Zeitfenstern. Ist die Grafikkarte belegt, wartet der Planer, siehe [Videos planen](#videos-planen)
- **Speicherort wählbar:** eigener Ordner, Laufwerk oder SMB-Freigabe (NAS), mit Schreibtest und freiem Platz
- **Aktualisieren-Knopf:** holt die neueste Version (Windows: aus den Releases, Linux: aus diesem Repo); Videos und eigene Einstellungen bleiben erhalten
- **ComfyUI-Workflow** „AI Clips Story“ mit drei Nodes (Story-Prompt, Einstellungen, Rendern)

## Einrichtung prüfen und reparieren
Beim ersten Start öffnet sich die Seite **Einrichtung**, später findest du sie oben rechts beim Zahnrad.
- **Ein Klick reicht:** Was auf deinen Rechner passt, ist schon ausgewählt. **Installieren** lädt alles nacheinander.
- **Alles** ganz oben wählt alles an oder ab. Darunter hat jedes Teil einen eigenen Haken, Stimmen auch je Sprache. Die Gesamtgröße rechnet mit.
- Der **Pfeil** zeigt, wofür ein Teil ist, was geladen wird, Größe, Lizenz und den Knopf zum Reparieren.
- Sobald die nötigen Teile da sind, kannst du Videos machen, während der Rest noch lädt. Nach einem Abbruch geht es an derselben Stelle weiter,
  und ein Fehler bei einem Teil hält die anderen nicht auf. Vorhandenes wird erkannt und nicht angefasst.
- **Probelauf** spricht einen Satz und zeichnet ein Bild. So siehst du, ob wirklich alles läuft.
- **ComfyUI ist nicht im Installer enthalten**, weil der 2D-Comic es nicht braucht und es etwa 10 GB belegt. Ein vorhandenes
  ComfyUI wird erkannt und mitbenutzt. Fehlt es, kannst du es anhaken, es landet dann in `~/ComfyUI` (nur Nvidia-Karten).
  KI-Modelle sind eigene Haken darunter und nicht vorausgewählt.
- **Das Sprachmodell** ist ein normaler Haken in der Liste: Ollama und ein Gemma-4-Modell passend zur Grafikkarte (ab 12 GB das große, darunter ein kleineres).
  Das geht ohne Administratorrechte. Ein vorhandenes Ollama wird erkannt und mitbenutzt. Ohne Nvidia-Karte ist der Haken nicht vorausgewählt, weil es dann langsam ist.
  AI Clips startet es bei Bedarf selbst und beendet es danach wieder.

Der Browser-Teil des Programms muss dafür starten. Tut er das nicht, das Setup (Windows) oder `install.sh` (Linux) noch einmal ausführen.

### Lizenzen (Stand 23.12.2026, keine Rechtsberatung)
| Teil | Lizenz | Veröffentlichte Videos |
|---|---|---|
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE) | GPL 3.0 | ja, die Lizenz gilt für das Programm, [in der Regel nicht für das Ergebnis](https://www.gnu.org/licenses/gpl-faq.html#WhatCaseIsOutputGPL) |
| [Remotion](https://www.remotion.dev/docs/license) (2D-Comic) | eigene Lizenz | kostenlos für Einzelpersonen und Firmen bis 3 Leute, auch mit Einnahmen. Größere Firmen brauchen eine bezahlte Lizenz |
| [Kokoro](https://huggingface.co/hexgrad/Kokoro-82M) (Englisch) | Apache 2.0 | ja |
| [Thorsten](https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/thorsten/medium/MODEL_CARD) „medium“ (Deutsch) | CC0 | ja |
| [Supertonic 3](https://huggingface.co/Supertone/supertonic-3/blob/main/LICENSE) | OpenRAIL-M | ja, als KI-Stimme kennzeichnen |
| [Flux.1 schnell](https://huggingface.co/black-forest-labs/FLUX.1-schnell), Wan 2.2 [5B](https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B) und [14B](https://huggingface.co/Wan-AI/Wan2.2-I2V-A14B) | Apache 2.0 | ja |

Die Piper-Stimme „thorsten-high“ ist absichtlich nicht dabei: Sie baut auf der Stimme „lessac“ auf, deren
[Lizenz](https://www.cstr.ed.ac.uk/projects/blizzard/2013/lessac_blizzard2013/license.html) nur Forschung erlaubt. Alle weiteren Stimmen und Lizenzen stehen unter [Stimmen und Lizenzen](#stimmen-und-lizenzen).

## Benutzen
- **Symbol „AI Clips“** anklicken: AI Clips öffnet sich im eigenen Fenster. Klappt das nicht, öffnet sich der Browser (http://127.0.0.1:8765). Immer im Browser: `./start.sh --browser`.
- **Erstellen:** Preset anklicken und „Video erstellen“, Text brauchst du keinen. Oder unter „Eigener Text“ selbst eine Story eingeben oder aus der Sammlung wählen, Stil in der Mitte wählen, „Video erstellen“. Rechts stehen Länge, Stimme, Bild und Kanal, ein Klick auf die Zeile öffnet die Felder.
- **Aktualisieren** (oben rechts beim Zahnrad) zeigt mit einer Zahl an, wenn es eine neue Version gibt.
- **ComfyUI:** nach dem Neustart von ComfyUI den Workflow **AI Clips Story** öffnen. Gerendert wird im Python von AI Clips,
  fertige Videos landen in `ComfyUI/output/story_videos/`.
- **Eigene Einstellungen** gehören in `config.local.yaml` (überschreibt `config.yaml` und bleibt beim Aktualisieren erhalten).

### Texte auf Vorrat
Unter **Storys → Skripte**: Anzahl (bis 50), KI (lokal oder Claude), Sprache, Länge und Arten von Storys wählen, dann „Texte schreiben“. Die KI
schreibt die Texte nacheinander, du kannst währenddessen weiterarbeiten.
- **Themen** wiederholen sich nicht. Sind die Themen eines Presets aufgebraucht oder gibst du einen eigenen Wunsch ein, denkt sich die KI neue aus.
- **Texte** lesen, ändern, löschen, einzeln oder viele auf einmal als Video starten, einplanen oder in „Erstellen“ öffnen.
- **Lokal** ist kostenlos. Das Schreiben wartet, solange ein Video entsteht oder ein geplantes dran ist. **Claude** kostet Geld, vorher kommt eine
  Rückfrage, danach stehen die ungefähren Kosten bei jedem Text.
- **Anhalten** geht jederzeit. Wird AI Clips zwischendurch beendet, schreibt „Weiter schreiben“ den Rest.
- Die Texte liegen in `stories/skripte.json` (bleibt beim Aktualisieren erhalten).

### Videos planen
Seite **Planer**, oder „Einplanen“ neben „Video rendern“ für den Text, der gerade in „Erstellen“ steht.
- **Neu planen:** Quelle (Story-Sammlung, eigener Text oder Preset), Tag, Uhrzeit, Anzahl und Wiederholung wählen, zum Beispiel
  „10 Videos ab 2 Uhr, täglich“. Im selben Fenster stehen alle Einstellungen des Videos: Stil, Parts, Sekunden pro Part, Sprache, Kanal, Stimme, Tempo,
  Format, Auflösung und Untertitel. Ein Preset macht dafür Vorschläge, das Thema darf leer bleiben. Im Kalender lassen sich Termine mit der Maus verschieben.
- **Zeitfenster:** Außerhalb davon beginnt kein geplantes Video, auch keines, das voraussichtlich nicht mehr fertig würde. Der Rest wartet
  auf das nächste Fenster. „Video rendern“ von Hand geht immer. Die Dauer schätzt AI Clips aus deinen früheren Videos.
- **Grafikkarte:** Vor jedem Video prüft der Planer Auslastung und freien Speicher (nur Nvidia) und einen Spielmodus, falls es auf dem PC
  einen gibt. Ist etwas belegt, wartet er und zeigt den Grund. Andere Programme beendet er nie.
- **Der PC muss an sein.** Das Fenster darf zu sein: Unter Windows läuft AI Clips dann unsichtbar weiter, solange etwas geplant ist.
  Nach einem Neustart geht es erst weiter, wenn AI Clips offen ist oder „Nach dem Anmelden mitstarten“ eingeschaltet ist.
- **Ruhezustand:** Während ein geplantes Video entsteht, schläft der PC nicht von selbst ein. „PC aus dem Ruhezustand wecken“ ist freiwillig
  und klappt nicht auf jedem PC.
- **Verpasst:** War der PC aus, fragt der Planer, ob er nachholen oder überspringen soll (einstellbar).
- Nach zwei Fehlern hintereinander hält ein Termin an, statt die ganze Nacht weiterzuprobieren.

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

- **Automatisch an und aus (Linux mit systemd):** Ist der vorhandene Dienst `ollama.service` aus, startet AI Clips ihn, sobald du
  ihn brauchst, auch aus der Distrobox heraus. Etwa 15 Minuten nach der letzten Anfrage stoppt AI Clips ihn wieder, aber nur,
  wenn AI Clips ihn selbst gestartet hat und kein anderes Programm ihn benutzt. Dienst, Autostart und Modelle bleiben unverändert.
- Gibt es diesen Dienst nicht (auch unter Windows), startet AI Clips das installierte oder das selbst eingerichtete Ollama.
- Bei mehreren Parts endet jeder außer dem letzten an einer spannenden Stelle. Die Schnitte dürfen dafür etwas vom Gleichmaß abweichen.
- Länge im Wunsch: „3 Parts, ca. 3 Minuten“ versteht „KI schreibt“ und stellt Parts und Sekunden passend ein.
  „Mit Edit und Update“ hängt beides an die Story an, es wird auch vorgelesen.
- Vor jedem Rendern entlädt AI Clips das eingestellte Modell aus dem Grafikspeicher. Andere Modelle in Ollama bleiben unberührt.
- Bevor AI Clips ComfyUI startet, entlädt es das Sprachmodell. Solange ComfyUI für eine Funktion läuft, wartet die Textbearbeitung.
- **Ohne Modell** funktionieren eigene Texte (mit einem einfacheren Szenenplan), die Story-Sammlung und das Teilen in Parts weiter.

### So werden die Storys geschrieben
Das Sprachmodell sammelt erst Ideen (Streitpunkt, drei Wendungen, Überraschung, erster und letzter Satz) und schreibt dann danach.
Ton und Beispiele stehen in `rvf/ton.py`: normalerweise trockener Humor, bei Grusel und ernsten Themen Spannung ohne Witze. Umstellen geht
im eigenen Wunsch, zum Beispiel mit „lustig“, „ernst“, „gruselig“ oder „ohne Humor“.
Bei „Was wäre, wenn“ kommen zuerst drei Tatsachen und zwei Leute von dort dazu, danach wird jeder Abschnitt einzeln geschrieben und geschärft.

### Presets
Die eingebauten Presets stehen in `rvf/presets.py`, eigene in `stories/presets.json` (bleibt beim Aktualisieren erhalten). Ein eigenes Preset
merkt sich Themen, Aufbau und alles, was in „Erstellen“ rechts eingestellt ist. Ohne Thema wird gewürfelt, zuletzt benutzte Themen kommen
erst später wieder dran. Prüfe bei „Was wäre, wenn“ die Fakten, das Sprachmodell kann sich irren.

Für Entwickler: `presets.catalog(base)` listet alle Presets, `presets.job(base, cfg, id, language=…, topic=…)` schreibt eine Story und liefert die Felder für `POST /api/render`.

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
| `comfyui_nodes/`, `workflows/` | ComfyUI-Nodes und Workflows |
| `rvf/` | Programmcode (Stimme, Untertitel, Szenenplanung, Oberfläche) |

## Profile

| Profil | Subreddits | Stimme |
|---|---|---|
| hfy | HFY, humansarespaceorcs, WritingPrompts | am_michael |
| revenge | ProRevenge, MaliciousCompliance, pettyrevenge, NuclearRevenge | am_adam |
| drama | AmItheAsshole, AITAH, BestofRedditorUpdates, TrueOffMyChest | af_heart |
| creepy | LetsNotMeet, creepyencounters, Glitch_in_the_Matrix, Thetruthishere | bm_lewis |
| worklife | TalesFromTechSupport, TalesFromRetail, talesfromthefrontdesk, entitledparents, ChoosingBeggars | am_puck |
| tifu | tifu, confession, offmychest | af_bella |

## Beiträge von Reddit
Reddit lässt Programme keine Beiträge mehr frei laden: Der Abruf ohne Zugang ist gesperrt, neue Zugänge gibt es
seit dem 31.10.2026 nicht mehr, und die bestehenden enden im März 2027. AI Clips umgeht das nicht. So geht es trotzdem:
1. Seite **Reddit** öffnen, bei Bedarf Subreddit, Sortierung oder Suchwort wählen und „Reddit-Fenster öffnen“ klicken.
2. Im Reddit-Fenster ganz normal lesen. Eine Anmeldung bleibt gespeichert (`~/.local/share/ai-clips`, unter Windows `%LOCALAPPDATA%\ai-clips`).
3. Beitrag öffnen und **Beitrag übernehmen** klicken. AI Clips liest nur diesen einen offenen Beitrag und nur auf Klick.
4. Der Text geht mit Quelle weiter in die Bearbeitung. Lange Texte werden in Parts geteilt.

Ohne eigenes Fenster: Beitrag im Browser kopieren und auf der Reddit-Seite einfügen. Titel, Text, Autor und Subreddit werden erkannt.
Reddits Regeln erlauben eine gewerbliche Nutzung nur mit schriftlicher Erlaubnis.

Gemerkte Beiträge liegen nur auf deinem Rechner (`stories/reddit.json`).

## ComfyUI
ComfyUI rechnet KI-Clips und zeichnet Dinge, für die es keine fertige Zeichnung gibt. Sonst bleibt es aus, damit der Grafikspeicher frei ist.
- **Einstellungen → ComfyUI:** „Starten“ und „Stoppen“, dazu der freie Grafikspeicher und wer ihn gerade belegt
  (z. B. ein geladenes Ollama-Modell). Ist zu wenig frei, fragt AI Clips vor dem Start nach.
- Braucht eine Funktion ComfyUI, startet AI Clips es selbst, wartet, bis es bereit ist, und beendet es danach wieder.
- Gestoppt wird nur ein ComfyUI, das AI Clips selbst gestartet hat. Ein von Hand gestartetes bleibt unangetastet.
- Ordner und Startbefehl in `config.local.yaml`:
  ```yaml
  global:
    comfy:
      dir: ~/ComfyUI        # Standard
      start: start.sh       # unter Windows run_nvidia_gpu.bat
      min_free_gb: 10       # so viel Grafikspeicher muss frei sein
  ```
- Die AI-Clips-Nodes für ComfyUI liegen in `comfyui_nodes/`, der fertige Workflow in `workflows/comfyui_story_workflow.json`.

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
- **Deutsch pro Profil**: Stimme und Hashtags stehen unter `de:` im Profil, z. B. `de: {voice: {voice: st_F1, speed: 1.05}}`
- **Eigene Storys in die Sammlung**: in `library/texte/<profil>.txt` eintragen (Aufbau steht in `library/build.py`), dann `python library/build.py`

## Stimmen und Lizenzen
Alle Stimmen laufen lokal. Unter **Stile & Sounds → Stimmen** wählst du eine Sprache, siehst Größe und Lizenz und klickst auf
„Laden“. Was schon im Ordner `models/` liegt, zählt als geladen. In ComfyUI und auf der Kommandozeile wird eine fehlende
Stimme beim ersten Gebrauch geladen.

| Stimmen | Sprachen | Größe | Lizenz |
|---|---|---|---|
| Kokoro (14 Stimmen) | Englisch | 354 MB | Apache 2.0 |
| Supertonic 3 (Frau 1-5, Mann 1-5) | 31 Sprachen in einem Paket: Arabisch, Bulgarisch, Dänisch, Deutsch, Englisch, Estnisch, Finnisch, Französisch, Griechisch, Hindi, Indonesisch, Italienisch, Japanisch, Koreanisch, Kroatisch, Lettisch, Litauisch, Niederländisch, Polnisch, Portugiesisch, Rumänisch, Russisch, Schwedisch, Slowakisch, Slowenisch, Spanisch, Tschechisch, Türkisch, Ukrainisch, Ungarisch, Vietnamesisch | 400 MB | OpenRAIL-M: Veröffentlichen erlaubt, aber das Video muss als KI-erzeugt gekennzeichnet sein. Der Hinweis steht automatisch in der Beschreibung |
| Qwen3-TTS (Jonas, Lena und die Erzähler Ben, Finn, Nils, Mia) | Deutsch, Englisch, Spanisch, Französisch, Italienisch, Portugiesisch, Russisch, Japanisch, Koreanisch, Chinesisch | etwa 7,6 GB Download, 13 GB auf der Platte (mit PyTorch) | Apache 2.0. Gedacht für Nvidia-Karten, ohne Karte sehr langsam |
| Piper: Thorsten (neutral oder mit Gefühl), Kerstin | Deutsch | je 63-77 MB | CC0 (Kerstin: Basismodell mit Hi-Fi TTS, CC BY 4.0) |
| Piper: Chaowen, Edon, Ganji, Chitwan, Talesyntese, Nationalbibliothek | Chinesisch, Albanisch, Persisch, Nepalesisch, Norwegisch | je 63-77 MB | CC0 |
| Piper: Universität Bangor, Maider, Antton, Talrómur, ISSAI | Walisisch, Baskisch, Isländisch, Kasachisch | je 63-128 MB | CC BY 4.0 |
| Piper: Google-Stimmen, Ona | Afrikaans, Bengalisch, Gujarati, Kannada, Malayalam, Marathi, Nepalesisch, Singhalesisch, Tamil, Telugu, Katalanisch | je 63-77 MB | CC BY-SA |

Diese sechs Stimmen kommen aus kurzen Vorlagen in `rvf/stimmen/`, die selbst künstlich erzeugt sind, nur aus einer Beschreibung:
Jonas, Lena, Ben, Finn und Nils von Qwen3-TTS, Mia von VoxCPM2 (beide Modelle Apache 2.0). Im Stil „Film“ ist Ben voreingestellt, sobald Qwen3-TTS eingerichtet ist. Qwen und Supertonic sprechen mehrere Sätze am Stück, damit Satzmelodie und
Pausen natürlicher sind. Supertonic klingt mit Tempo 1.05 am natürlichsten, ab etwa 1.2 wirkt es gehetzt.

Der Vortrag ist nicht gleichmäßig: Lange Sätze laufen etwas schneller, vor einer Pointe, einer Wendung, einem neuen Absatz und dem letzten Satz macht
die Stimme eine Pause und wird langsamer. Die Regeln stehen in `rvf/vortrag.py` und gelten für alle Stimmen und auch für eigene Texte.

Bei CC BY und CC BY-SA steht die Namensnennung automatisch in der Beschreibung zum Video.

Spricht Supertonic ein deutsches Wort falsch aus, hilft oft eine andere Schreibweise nur für die Stimme. Die Liste steht in
`rvf/aussprache.py`, die Untertitel bleiben unverändert.

**Qualität:** Jede Sprache wurde vorgelesen und mit einer Spracherkennung zurückgelesen. Das prüft nur, ob man die Wörter
versteht, nicht ob es natürlich klingt. Muttersprachler haben nichts davon geprüft, auch nicht die kurzen Einblendungen
wie „Folgt für Teil 2“ (`rvf/lang_data.py`).
- **Gut verständlich:** alle Sprachen von Supertonic, dazu Afrikaans, Baskisch, Chinesisch, Kasachisch, Katalanisch, Norwegisch,
  Persisch, Walisisch.
- **Schwächer:** Albanisch, Isländisch, Kannada, Marathi, Nepalesisch.
- **Schwach oder nicht sicher prüfbar:** Bengalisch, Gujarati, Malayalam, Singhalesisch, Tamil, Telugu.

Bewusst nicht dabei: Piper `thorsten-high`, weil sie auf der Stimme „lessac“ aufbaut, deren Daten nur für Forschung frei
sind. Thai, Hebräisch, Luxemburgisch und Kurdisch gibt es nur mit nicht kommerzieller Lizenz. Bei Urdu, Swahili, Georgisch
und Armenisch ist die Lizenz der Aufnahmen unklar.

**Schriften:** Baloo, Rubik, Dela Gothic One, Jua und Noto Sans (alle SIL Open Font License), Luckiest Guy (Apache 2.0).

## Lizenz
AI Clips steht unter der **GNU General Public License 3.0 oder neuer** (Datei [LICENSE](LICENSE)). Du darfst das Programm
benutzen, verändern und weitergeben. Gibst du eine veränderte Fassung weiter, muss sie ebenfalls unter der GPL stehen und
den Quelltext mitliefern. Die Lizenz gilt für das Programm, nicht für die Videos, die du damit machst.
Für die Bibliothek Remotion gibt es eine zusätzliche Erlaubnis, siehe [LICENSES/Remotion-Ausnahme.md](LICENSES/Remotion-Ausnahme.md).

Mitgeliefert und nicht unter der GPL:
| Teil | Ort | Lizenz |
|---|---|---|
| Schrift „Luckiest Guy“ (Astigmatic) | `cartoon/public/luckiest.woff2`, `blender/luckiest.ttf`, `clay/luckiest.ttf` | Apache 2.0, siehe [LICENSES/Apache-2.0-LuckiestGuy.txt](LICENSES/Apache-2.0-LuckiestGuy.txt) |
| Schrift „Patrick Hand“ | `blender/film/hand.ttf` | SIL Open Font License 1.1, siehe [LICENSES/OFL-1.1-PatrickHand.txt](LICENSES/OFL-1.1-PatrickHand.txt) |
| Schrift „Poppins“ (ExtraBold) | `assets/film-cap.ttf` | SIL Open Font License 1.1, siehe [LICENSES/OFL-1.1-Poppins.txt](LICENSES/OFL-1.1-Poppins.txt) |

Alles andere im Repo ist für AI Clips selbst entstanden und steht unter der GPL: Programmcode, Storys, Szenenpläne,
die vorgerechneten Figuren, Räume und Gegenstände der 3D- und Knete-Stile (mit den Skripten in `blender/` und `clay/` erzeugt),
Geräusche und Musik (mit den Skripten in `cartoon/tools/` erzeugt) und die Vorschaubilder.

Nicht im Repo, sondern beim Einrichten nachgeladen, jeweils mit eigener Lizenz (siehe [Lizenzen](#lizenzen-stand-23122026-keine-rechtsberatung)
und [packaging/LIZENZEN.md](packaging/LIZENZEN.md)): Python-Pakete wie Piper (GPL 3.0), npm-Pakete wie Remotion (eigene Lizenz,
kostenlos für Einzelpersonen und Firmen bis 3 Leute) und Open Peeps (CC0), Stimmen und KI-Modelle.

## Hinweise
- Die Storys der Sammlung sind frei erfunden. Das steht auch in der Beschreibung zum Video.
- Reddit-Texte gehören ihren Autoren: vor dem Veröffentlichen um Erlaubnis fragen. Credit steht automatisch in der Caption; r/nosleep ist bewusst
  nicht drin, weil dort Weiterverwendung ohne Erlaubnis verboten ist.
- Schimpfwörter werden für Instagram automatisch entschärft (`soften: false` pro Profil schaltet das ab).
- Bei Instagram das Label "Mit KI erstellt" setzen (KI-Stimme).

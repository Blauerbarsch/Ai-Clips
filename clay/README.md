# Bilder für die Stile „Knete“ und „Knete-Früchte“

Eigene Knetfiguren, Räume und Gegenstände, gerechnet mit Blender (Python-Modul `bpy`, kostenlos, lokal).
Zum Benutzen von AI Clips braucht man diesen Ordner **nicht**: Die Bilder liegen fertig in `cartoon/public/knete/`.
Zusammengesetzt und bewegt wird alles in `cartoon/src/clay.tsx`, ohne Blender und ohne Grafikkarte.

Wie im Trickfilm werden fertige Teile getauscht: ein Körper je Haltung (mit Zwischenbildern), ein Kopf je Mimik mit drei Mündern,
von vorn und von der Seite. Kopf und Körper treffen sich am Halspunkt, deshalb passt jeder Kopf auf jeden Körper (Raumanzug).

    uv venv --python 3.13 .venv && uv pip install -r requirements.txt
    python kit.py ole gerda --out teile                      # Figuren, fertige Bilder werden übersprungen
    python kit.py dinge --out teile                          # Gegenstände
    python kit.py kulissen --scale .75 --samples 8 --out teile
    python pack.py teile ../cartoon/public/knete             # zuschneiden, WebP, kit.json
    python kit.py ole --out test --scale .4 --only pose_stand,vorn_froh_1      # schneller Test

Eine Figur sind 88 Bilder, auf 4 Prozessorkernen ohne Grafikkarte ungefähr eine Viertelstunde.

- `sculpt.py`: formt Knetkörper (zusammendrücken, eindrücken, bemalen, Daumendellen)
- `materials.py`: Knete mit Fingerabdrücken, Augen, Lampen
- `figure.py`: Menschen (`PEOPLE`), Mimik (`FACES`), Kleidung und Frisuren
- `fruits.py`: Erdbeere, Banane, Zitrone, Avocado, Orange
- `scifi.py`: vier Aliens, Roboter, Raumanzug
- `kit.py`: Haltungen (`POSES`) und Einzelteile, `things.py`: Gegenstände (Formen aus `blender/dinge.py`), `places.py`: 15 Orte
- `basement.py`, `stills.py`, `caption.py`: Keller und die ersten Standbilder in einem Stück
- `luckiest.ttf`: Luckiest Guy (Apache-Lizenz 2.0), aus `cartoon/public/luckiest.woff2` umgewandelt

Neue Figur: Eintrag in `PEOPLE` oder `FRUITS`, rechnen, packen, Namen in `cartoon/src/styles/knete/index.tsx` ergänzen.

# Bilder für die 3D-Stile

Hier entstehen die fertigen Bildteile für die Stile Handpuppen, Sprechende Sachen, Comic in 3D, Ballonfiguren, In dieser Stadt und Kinofilm.
Zum Benutzen von AI Clips braucht man diesen Ordner **nicht**: Die Bilder liegen fertig in `cartoon/public/`.
Nur wer Figuren ändern oder neue bauen will, braucht Blender als Python-Modul (kostenlos, GPL; die Bilder daraus sind frei nutzbar):

    pip install -r requirements.txt                              # Python 3.13
    python puppen.py --out ../cartoon/public/puppen --scale .75  # rechnet nur, was noch fehlt (--neu: alles)
    python puppen.py --out /tmp/test --figur mia --stimmung froh --scale .3      # schneller Test
    python kulisse.py --stil puppen --out ../cartoon/public/raum3d               # Räume, Theken, Gegenstände
    python sachen.py --out ../cartoon/public/sachen --scale .85
    python kulisse.py --stil sachen --out ../cartoon/public/sachen --nur theke/  # der Küchentisch
    python kulisse.py --stil comic3d --out ../cartoon/public/comic3d --scale .85
    python leute.py --stil comic3d --out ../cartoon/public/comic3d --scale .9    # rechnet mit EEVEE, braucht libEGL
    python leute.py --stil ballon --out ../cartoon/public/ballon --scale .85
    python stadt.py --out ../cartoon/public/stadt --scale .9                     # Leute, Zuschauer, Riesen, Stadt
    python kino.py --out /tmp/kino --scale .95                                   # Leute mit Haaren, etwa 8 Minuten je Figur
    python kino.py --out /tmp/kino --nur ort --scale .5                          # Räume und Straße mit Unschärfe
    python kino.py --out /tmp/kino --nach ../cartoon/public/kino                 # übernehmen, Farben etwas kräftiger

- `form.py`: weiche Körper aus Distanzfeldern (zusammendrücken, eindrücken, bemalen), aus dem Knete-Stil
- `bau.py`: Materialien, Augen, Lider, Fell, Licht
- `stimmung.py`: 12 Stimmungen und die Mundformen, je Mund drei Stufen (zu, halb, offen); die Handpuppen öffnen Stufe 3 weiter (`WEIT` in puppen.py)
- `teile.py`: rechnet ein Teil freigestellt und schreibt Größe und Drehpunkt in `kit.json`
- `raeume.py`, `dinge.py`, `weltraum.py`: Kulissen und Gegenstände, die sich die Stile teilen; `comic3d.py` zeichnet sie mit Tuschelinie
- `leute.py`: Leute und Alien für Comic in 3D und Ballonfiguren, `sachen.py`: die sprechenden Sachen
- `stadt.py`: Klötzchen-Leute, ganze Stadt mit Fluchtpunkt, Riesentiere, Regel-Schild; `kino.py`: Kopf aus einem Guss mit einzelnen Haaren.
  Beide rechnen offene Münder nur im Mundbereich und setzen sie in das fertige Gesicht ein, das spart etwa die Hälfte der Zeit
- `luckiest.ttf`: Luckiest Guy (Apache-Lizenz 2.0)

Zusammengesetzt und bewegt wird alles in `cartoon/src/sprite3d.tsx`.

## Stil „Film“ (`film/`)

Hier wird nichts vorgerechnet: `film/drehen.py` läuft bei jedem Video und rechnet ganze Einstellungen. Den Auftrag schreibt `rvf/film.py`.

- `figur.py`: Figur als Gelenkkette, Haare, Licht, Kamera. `orte.py`: 14 Orte für Tag, Abend und Nacht. `gruppen.py`: was im Raum steht, in der Anzahl aus dem Text (zwölf Puppen, drei Hunde), mit Nummern beim Zählen. `spiel.py`: Handlungen, Gefühle, Requisiten, Ereignisse. `drehen.py`: Kamerawahl und Rechnen.
- Neuer Ort: Funktion in `orte.py`, in `ORTE` eintragen, Name in `PLACES` in `rvf/film_plan.py` und in der Anleitung dort. Neue Handlung ebenso: `spiel.py`, `HANDLUNGEN`, `ACTS`. `tests/test_film.py` prüft, ob beide Seiten zusammenpassen.
- Probebilder: Auftrag mit `"stills": [0.5]` und kleiner Größe, siehe Kopf von `drehen.py`.

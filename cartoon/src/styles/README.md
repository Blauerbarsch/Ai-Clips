# Neuen Stil anlegen

Ein Stil ist ein eigener Ordner. Sonst muss keine Datei geändert werden, deshalb kommen sich mehrere Stile nicht in die Quere.

    cartoon/src/styles/<id>/style.json    Name, Text, order (Reihenfolge in der Oberfläche)
    cartoon/src/styles/<id>/index.tsx     export default { Actor, Backdrop, ... } (siehe types.ts)
    assets/previews/<id>.jpg              Vorschaubild, 720x1280 (dazu <id>.mp4, sobald es einen Clip gibt)

`<id>`: nur a-z, 0-9 und _. Oberfläche, ComfyUI-Nodes und Renderer finden den Ordner von selbst.

- Alle Stile zeichnen **denselben Szenenplan** (`rvf/cartoon_plan.py`). So geht jeder Stil mit allen Storys, Sprachen und Parts.
  Jede Mimik, Haltung, Bewegung, jeder Ort und jeder Gegenstand aus dem Plan muss also etwas Sinnvolles zeigen.
- Was ein Stil weglässt, kommt aus dem 2D-Comic. Oft reicht `Actor`. `Scene` ersetzt die ganze Szene.
- `useMotion` (kit.tsx) liefert Mimikwechsel, Hüpfen, Zittern und Hereinlaufen. `rig.tsx` liefert Gesichter und Gelenke
  für Figuren aus Formen: `faceOf`, `poseOf`, `Face`.
- Schrift: überall `fontFamily: "var(--comic)"` statt „Luckiest“, sonst fehlen Buchstaben in vielen der 50 Sprachen.
  `fonts.ts` hat dazu `upper`, `fitSize` und `isRtl` (Arabisch, Persisch von rechts nach links).
- `puppet.ts`, `puppetface.tsx`, `furniture.tsx` und `stage.tsx` sind eine Alternative zu `rig.tsx` für ganze `Scene`-Stile: Gelenkpuppe mit
  Füßen am Boden, Blickrichtung, Mund im Takt der Wortzeiten, dazu Möbel und Gegenstände, die jeder Stil mit eigenem Pinsel zeichnet.
- `past.tsx` zeichnet mit dem Pinsel des Stils Dorf und Markt aus früheren Zeiten, Wikingerdorf am Fjord, Schiff auf dem Meer, Steinbruch, Wald und Berge. `sharedSet` und `isShared` fassen diese Orte und den Weltraum zusammen, jeder Stil braucht nur diesen einen Aufruf.
- `outfit.tsx` legt fest, was eine Figur in der ganzen Story trägt (`cast[id].outfit`: plain, sweater, hoodie, suit, dress, doctor). Kleidung nie aus der
  Haltung (`body`) ableiten, sonst zieht sich die Figur in jeder Szene um. `helmet` und `tunic` sind die Wikinger-Tracht.
- `space.tsx` zeichnet mit demselben Pinsel den Weltraum: `spaceSet` für die Orte in `SPACE`, `crest` für Alien-Köpfe und Roboter,
  `suitPanel`, `suitCollar` und `Dome` für den Raumanzug. Die Art einer Figur steht in `cast[id].species`. `body.tsx` ist die Figur aus einem
  Stück (Früchte, Aliens im 2D-Comic). Die Geräusche macht `cartoon/tools/make_space_sfx.py`.
- `sprite3d.tsx` baut Stile aus fertigen 3D-Bildern: `makeStyle3D` stellt vorgerechnete Köpfe, Körper und Arme in Kulissen und bewegt sie
  (Handpuppen). Die Bilder entstehen einmalig im Ordner `blender/`, zum Benutzen braucht man kein Blender.
- `clay.tsx` ist der Knete-Stil auf demselben Gerüst. Seine Bilder entstehen in `clay/` mit Blender, zum Benutzen braucht man es nicht.
- `"choice": true` in style.json hängt an den letzten Part eine kurze Abstimmung A/B an (Texte je Sprache in `rvf/lang_data.py`).
- `"tested": true` in style.json nimmt das Schild „Neu, noch nicht getestet“ weg. Erst setzen, wenn ein Testvideo auf dem PC gut aussah.
- `stock.tsx` ist der feste Vorrat häufiger Dinge (Nadel, Schiff, Robbe …), `rvf/stock.py` ordnet die Wörter zu. Neues Ding: Zeichnung in `DRAW`,
  Wörter in `WORDS`. Stile mit eigenem Pinsel geben ihn als `brush` an.
- `"thing"` in style.json beschreibt auf Englisch den Look für Dinge, die das Bild-Modell eigens für eine Story zeichnet (`rvf/things.py`,
  bewegt von `shown.tsx`), `"thing_border": false` lässt den weißen Aufkleber-Rand weg. Ohne Angabe gilt der 2D-Comic. Szenen können
  ohne Figuren kommen (`actors` leer), dann füllt das Ding das Bild.
- `sounds` in index.tsx ersetzt einzelne Geräusche (`boom`, `pop`, …) und mit `music` die Hintergrundmusik, Pfade ab `cartoon/public/`.
- Wann ein Geräusch kommt, steht für alle Stile in `cartoon/src/sound.ts`: nie beim Bildwechsel, höchstens alle 1,6 Sekunden eins, derselbe
  Klang frühestens nach 7 Sekunden wieder. Geräusche und Musik macht `cartoon/tools/make_sounds.py`.
- Schnell halten: kein `filter: blur` und kein `drop-shadow` um große Flächen, kein `opacity` um ganze Figuren (lieber gemischte Farbe oder
  `fillOpacity`), Papier- oder Filmkorn einmal in `Overlay` statt in jedem Teil. Das machte drei Stile 2- bis 5-mal so schnell.
- Bilder und Töne eines Stils liegen in `cartoon/public/<id>/`. Nur eigene oder frei nutzbare Bausteine, Quelle dazuschreiben.

Prüfen mit Standbildern, ohne Video und ohne Stimme:

    python scripts/stil_probe.py <id> --story hfy-01-de --out /tmp/probe      # ein Bild pro Szene
    python scripts/stil_probe.py <id> --bogen --out /tmp/probe                # alle Gesichter und Haltungen

# Auftrag: Vergleichbare Web-AR-Projekte prüfen und daraus lernen

Für: ein zweites KI-Modell (z. B. Gemini), das parallel zu Claude arbeitet.
Gehört zu: Issue #12. Erstellt von Claude (Opus 5.5) am 17.12.2026.

Claude bearbeitet dieselbe Aufgabe. Ziel ist eine **zweite, unabhängige Meinung**. Deshalb gilt:
**Lies `docs/recherche/Web-AR-Vergleich_Claude.md` erst, wenn deine eigene Datei fertig und committet ist.**

---

## 1. Worum es geht

Unser Projekt ist ein Visuelles Positionierungssystem (VPS) im mobilen Browser: Position in Metern und Blickrichtung, ohne App, ohne ARCore/ARKit, ohne Server-Code. Vorher lesen:

- `CLAUDE.md` (Regeln, Invarianten)
- `docs/00_Stand_der_Arbeiten.md` (was gerade läuft)
- `docs/01_Architektur.md` (wie die Seite arbeitet)
- `docs/05_Offene_Punkte_und_Ideen.md` (unsere Baustellen)

Kurz gesagt: Alle 0,4–1,2 s sucht ein Web Worker mit OpenCV.js ORB-Merkmale im Kamerabild, vergleicht sie per Brute Force mit 69.057 Kartenmerkmalen (3D, aus COLMAP) und rechnet mit PnP-RANSAC die Lage. Dazwischen kommt die Drehung aus dem Lagesensor, **die Position steht still**.

## 2. Die Fragen

Prüfe die Projekte darauf, ob sie bei **diesen Baustellen** helfen. Jede Empfehlung muss einer davon zugeordnet sein:

| Kürzel | Baustelle | Quelle |
|---|---|---|
| P1 | Position zwischen zwei Ortungen nachführen (heute: steht still) | docs/05 B2 |
| P2 | Wiederfinden ohne Vorwissen schneller als 2,5–3,8 s | docs/05 A3, C1 |
| P3 | Robustheit bei Schnee, Dämmerung, geparkten Autos | docs/05 A1, A4 |
| P4 | iPhone/Safari (Kamera, Sensor-Erlaubnis, Speicher, WASM im Worker) | docs/05 D1 |
| P5 | Ladegröße und Rechenzeit (OpenCV.js ≈ 9 MB, Brute-Force-Abgleich) | docs/05 C3, C4 |
| P6 | Sensorfusion: Gyroskop, Verzögerung Bild ↔ Sensor, Glättung | docs/05 B1 |
| P7 | Norden und GPS (Karte an die Welt anbinden) | docs/05 E2 |
| P8 | Testen: Simulation, aufgezeichnete Läufe, Messgrößen | CLAUDE.md „Messen“ |

## 3. Startliste

Die Liste stammt aus einer GitHub-Suche (Issue #12). **Ergänze selbst**: Suche eigenständig nach weiteren Projekten, auch mit anderen Suchbegriffen (z. B. Fachartikel mit Code, Projekte außerhalb von GitHub wie GitLab). Neue Funde extra kennzeichnen.

- FunwayHQ/quar_engine
- alanross/AlvaAR, WangZhewei1027/ArgusAR
- rsasaki0109/visual-map-localizer (und hloc / COLMAP-Ortung allgemein)
- hiukim/mind-ar-js
- AR-js-org/AR.js, AR-js-org/locar.js
- webarkit (ARnft, WebARKitLib, opencv-em), jcmellado/js-aruco, inspirit/jsfeat
- WebAR-rocks/WebAR.rocks.object
- 8thwall/8thwall, MozillaReality/webxr-geospatial, immersive-web/image-tracking

## 4. Wie arbeiten

1. **Code lesen, nicht nur die README.** Aussagen mit Datei und Zeile belegen (`pfad/datei.rs:123`). Wenn du nur die README gelesen hast, schreib das dazu.
2. **Fremden Code nicht ausführen**, nicht bauen, nichts daraus installieren. Nur lesen.
3. **Lizenz prüfen.** Wir dürfen nur Ideen aus GPL-Code übernehmen, keinen Code. MIT, BSD und Apache sind unproblematisch (Hinweis auf die Herkunft im Code).
4. **Behauptungen der Projekte nicht als Messung ausgeben.** „Laut README 5 ms pro Bild“ statt „5 ms pro Bild“.
5. Wenn eine Idee eine Messung bei uns braucht, nenne das Skript und die Messgröße, z. B. `karten_vergleich.py --modus raeumlich`, Trefferquote gestört.

## 5. Ergebnis

Eine Datei: `docs/recherche/Web-AR-Vergleich_<Modell>.md`, z. B. `Web-AR-Vergleich_Gemini.md`. Diese Gliederung bitte einhalten, damit sich beide Ergebnisse Abschnitt für Abschnitt vergleichen lassen:

1. **Kurzfazit** (höchstens 10 Zeilen): Welche drei Projekte helfen am meisten und warum?
2. **Übersicht** als Tabelle: Projekt · Lizenz · Läuft auf iOS? · Gelesen (Code/README) · hilft bei (P1…P8) · Bewertung (hoch/mittel/gering).
3. **Je Projekt** ein Abschnitt: was es technisch macht, was wir lernen können (mit Datei:Zeile), was nicht passt.
4. **Empfehlungen**, nummeriert und nach Nutzen sortiert. Je Empfehlung: Baustelle (P1…P8), Vorbild (Projekt + Datei), Aufwand (klein/mittel/groß), wie wir den Nutzen messen würden.
5. **Was nicht geprüft wurde.**

Sprache: Deutsch, kurze Sätze, wie in `docs/`.

## 6. Abgabe

- Eigener Branch `docs/recherche-web-ar-<modell>` von `main`, ein Pull Request mit `Refs #12`. Nicht auf Claudes Branch committen.
- Im PR-Text das Modell nennen.
- Danach: Claudes Datei lesen und in Issue #12 kommentieren:
  - Wo stimmen wir überein?
  - Wo widersprechen wir uns? Wer hat es am Code belegt?
  - Was hat nur eines der Modelle gefunden?
- Konkrete Folgeaufgaben **nicht** gleich umsetzen, sondern als Vorschlag in den Kommentar. Der Mensch entscheidet, was ein eigenes Issue wird.

## 7. Nicht tun

- `web/index.html`, die Pipeline oder die Kartendaten ändern. Das ist eine reine Recherche.
- Über den Share-Connector etwas veröffentlichen.
- Ergebnisse schätzen und als gemessen ausgeben.

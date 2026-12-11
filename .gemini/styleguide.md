Bitte führe alle Code-Reviews auf Deutsch durch und prüfe streng gegen diese Projektregeln:
# Projektregeln & Architektur-Kontext: Mini-VPS im Browser

## Ziel & Rahmenbedingungen
- Visuelles Positionierungssystem (6-DoF: Position in Metern + Blickrichtung) rein im mobilen Browser (Android Chrome & iOS Safari), ohne App, ohne ARCore/ARKit.
- **Kein Backend / kein PHP:** Der Zielserver (`share.morgenluft.jetzt`) liefert ausschlieÃŸlich statische Dateien aus.
- **Kein Frontend-Build-Framework:** `web/index.html` bleibt eine eigenstÃ¤ndige, direkt lauffÃ¤hige Datei (Vanilla JS, WebGL2, Web Worker mit OpenCV.js 4.10 WASM).

## Unantastbare technische Invarianten
1. **Koordinatensysteme (alle 3x3-Matrizen zeilenweise / row-major):**
   - **Kamera (OpenCV):** x rechts, y unten, z nach vorn.
   - **Lokaler Kartenrahmen (`map_*`):** rechtshÃ¤ndig, Ursprung = Boden unter der Markierung, **y nach oben**, Einheit Meter.
   - **Panorama-Welt:** x rechts, **y unten**, z vorn; Ãœbergang in lokalen Rahmen Ã¼ber `A` (`A_pano2local`).
   - Details stehen verbindlich in `docs/02_Koordinaten_und_Formate.md`.
2. **WASM-Speicherdisziplin im Worker (`WORKER_SRC`):**
   - Jedes erzeugte `cv.Mat`, `cv.KeyPointVector`, `cv.DMatchVectorVector` MUSS in jedem Codepfad (auch bei Fehlern/FrÃ¼habbruch) per `.delete()` freigegeben werden.
3. **AbwÃ¤rtskompatibilitÃ¤t der Protokolle:**
   - CSV-Spalten (`CSV_COLS`), Semikolon-Trennung und Dezimalkomma beibehalten bzw. neue Spalten nur hinten anhÃ¤ngen.

## Pflicht-Tests vor jedem Pull Request
- **Bei Ã„nderungen an `web/index.html`:**
  1. `python pipeline/tests/make_testvideos.py --out testvideos`
  2. `python pipeline/tests/test_headless.py --cam testvideos/still.y4m --name markierung --sekunden 20`
  3. `python pipeline/tests/test_schwache_ortung.py --cam testvideos/stoerung.y4m --sekunden 30`
  4. `python pipeline/tests/test_protokoll_speichern.py --cam testvideos/still.y4m`
- **Bei Ã„nderungen an `pipeline/karte/` oder den Kartendaten:**
  - `pnptest2.py` (gegen die 122 zurÃ¼ckgehaltenen Rundgang-Testbilder) und `markertest.py` ausfÃ¼hren; Trefferquote, Median-Fehler (m) und Laufzeit (ms) im PR dokumentieren.
  - Rohdaten liegen im GitHub Release `v3.3-basis` (`vps-rohdaten-naunyn38-v3.3.zip`).

## Aktueller Stand & NÃ¤chste PrioritÃ¤ten (Status)
- Basis: Version 3.3 (Stand 11.12.2026), siehe `docs/01_Architektur.md` bis `docs/05_Offene_Punkte_und_Ideen.md`.
- Top-Baustellen fÃ¼r v3.4:
  1. Doppeltes Laden von `opencv.js` im Hauptthread entfernen (`window.cv` ungenutzt).
  2. Lowe-Ratio-Test im Worker rÃ¤umlich entkoppeln (`knnMatch` k=6, Mindestabstand 0,25 m zwischen bestem und zweitbestem 3D-Punkt gegen Duplikat-Selbstblockade).
  3. `posHeld`-Blockade beim normalen Gehen sowie `capT`-Erkennung (`meta.captureTime`) beheben.
  4. iOS-Safari-KompatibilitÃ¤t (`<video>` im DOM, IndexedDB als `ArrayBuffer`, `createImageBitmap`-Fallback, lokales `/opencv.js` als Standard).

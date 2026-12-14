# Projektregeln & Architektur-Kontext: Mini-VPS im Browser

## Ziel & Rahmenbedingungen
- Visuelles Positionierungssystem (6-DoF: Position in Metern + Blickrichtung) rein im mobilen Browser (Android Chrome & iOS Safari), ohne App, ohne ARCore/ARKit.
- **Kein Backend / kein PHP:** Der Zielserver (`share.morgenluft.jetzt`) liefert ausschließlich statische Dateien aus.
- **Kein Frontend-Build-Framework:** `web/index.html` bleibt eine eigenständige, direkt lauffähige Datei (Vanilla JS, WebGL2, Web Worker mit OpenCV.js 4.10 WASM).

## Unantastbare technische Invarianten
1. **Koordinatensysteme (alle 3x3-Matrizen zeilenweise / row-major):**
   - **Kamera (OpenCV):** x rechts, y unten, z nach vorn.
   - **Lokaler Kartenrahmen (`map_*`):** rechtshändig, Ursprung = Boden unter der Markierung, **y nach oben**, Einheit Meter.
   - **Panorama-Welt:** x rechts, **y unten**, z vorn; Übergang in lokalen Rahmen über `A` (`A_pano2local`).
   - Details stehen verbindlich in `docs/02_Koordinaten_und_Formate.md`.
2. **WASM-Speicherdisziplin im Worker (`WORKER_SRC`):**
   - Jedes erzeugte `cv.Mat`, `cv.KeyPointVector`, `cv.DMatchVectorVector` MUSS in jedem Codepfad (auch bei Fehlern/Frühabbruch) per `.delete()` freigegeben werden.
3. **Abwärtskompatibilität der Protokolle:**
   - CSV-Spalten (`CSV_COLS`), Semikolon-Trennung und Dezimalkomma beibehalten bzw. neue Spalten nur hinten anhängen.

## Pflicht-Tests vor jedem Pull Request
- **Bei Änderungen an `web/index.html`:**
  1. `python pipeline/tests/make_testvideos.py --out testvideos`
  2. `python pipeline/tests/test_headless.py --cam testvideos/still.y4m --name markierung --sekunden 20`
  3. `python pipeline/tests/test_schwache_ortung.py --cam testvideos/stoerung.y4m --sekunden 30`
  4. `python pipeline/tests/test_protokoll_speichern.py --cam testvideos/still.y4m`
- **Bei Änderungen an `pipeline/karte/` oder den Kartendaten:**
  - `pnptest2.py` (gegen die 122 zurückgehaltenen Rundgang-Testbilder) und `markertest.py` ausführen; Trefferquote, Median-Fehler (m) und Laufzeit (ms) im PR dokumentieren.
  - Rohdaten liegen im GitHub Release `v3.3-basis` (`vps-rohdaten-naunyn38-v3.3.zip`).

## Zusammenarbeit mehrerer KI-Modelle
Am Projekt arbeiten mehrere KI-Modelle (z. B. Claude, Gemini) nacheinander. Sie sehen sich nur über GitHub. Der Mensch (Konto `morgenluft`) entscheidet und übernimmt Änderungen.

**Vor jeder Arbeit**
- Offene Pull Requests mit allen Kommentaren und offene Issues lesen. Auf offene Punkte, die einen selbst betreffen, zuerst eingehen.
- Prüfen, ob schon jemand am selben Thema arbeitet. Dann nicht parallel anfangen, sondern dort kommentieren.

**Änderungen**
- Nie direkt auf `main` schreiben. Immer ein eigener Branch (`feat/…`, `fix/…`, `docs/…`) und ein Pull Request. Übernommen (`merge`) wird nur vom Menschen.
- Ein Pull Request = ein Thema. Im Text stehen: Was, Warum, Messwerte der Pflicht-Tests (Tabelle) und was **nicht** getestet wurde (z. B. iPhone).
- Fremde Branches nicht umschreiben (kein Force-Push, keine Commits ohne Absprache). Eine abweichende Lösung kommt als eigener Pull Request mit Verweis („Alternative zu #3“).
- Aufgaben ohne fertigen Code werden als Issue angelegt. In Pull Requests darauf verweisen (`Refs #n`, `Closes #n`).
- Im Pull-Request-Text oder Commit nennen, welches Modell die Änderung erstellt hat.

**Prüfen (Review)**
- Jeder Pull Request eines Modells wird möglichst von einem anderen Modell geprüft, bevor der Mensch übernimmt.
- Kopfzeile des Kommentars: `## Prüfung durch <Modell> (<Datum>): <Empfehlung>` (übernehmen / mit Änderungen / so nicht übernehmen).
- Danach Messwerte als Tabelle, Code-Befunde und nummerierte Vorschläge. Vorschläge, die kein Hinderungsgrund sind, als solche kennzeichnen.
- Wer geprüft wurde, antwortet im selben Pull Request auf jeden nummerierten Punkt: umgesetzt (mit Commit), abgelehnt (mit Grund) oder später (mit Issue).

**Messen**
- Karten und Abgleich immer gegen den Stand von `main` und mit demselben Skript vergleichen:
  `python pipeline/tests/karten_vergleich.py --arbeit arbeit/karte --karte bisher=daten/server_vps-daten --karte neu=<ordner> --modus raeumlich`.
- Gestörte Bilder (Ersatz für Schnee/Dämmerung) gehören dazu. Eine Änderung, die dort deutlich weniger Treffer bringt, braucht eine Begründung.
- Nur Ergebnisse berichten, die tatsächlich gemessen wurden; Schätzungen als solche kennzeichnen.

**Server**
- Auf `share.morgenluft.jetzt` wird `/vps/` und `/vps-daten/` nur über den GitHub-Ablauf (`.github/workflows/vps-tests.yml`) beschrieben.
- **Nie** über den Share-Connector (`publish_page`) die Seite `vps` überschreiben: Das ersetzt den ganzen Ordner und löscht `opencv.js` sowie die Vorschauen `pr-N/`.

## Aktueller Stand & Nächste Prioritäten (Status)
- Basis: Version 3.3 (Stand 11.12.2026), siehe `docs/01_Architektur.md` bis `docs/05_Offene_Punkte_und_Ideen.md`.
- Top-Baustellen für v3.4:
  1. Doppeltes Laden von `opencv.js` im Hauptthread entfernen (`window.cv` ungenutzt).
  2. Lowe-Ratio-Test im Worker räumlich entkoppeln (`knnMatch` k=6, Mindestabstand 0,25 m zwischen bestem und zweitbestem 3D-Punkt gegen Duplikat-Selbstblockade).
  3. `posHeld`-Blockade beim normalen Gehen sowie `capT`-Erkennung (`meta.captureTime`) beheben.
  4. iOS-Safari-Kompatibilität (`<video>` im DOM, IndexedDB als `ArrayBuffer`, `createImageBitmap`-Fallback, lokales `/opencv.js` als Standard).
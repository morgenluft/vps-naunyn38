# 01 – Architektur der Web-Seite (Version 3.3)

Alles steckt in `web/index.html`: eine Datei, kein Build, kein Framework. Abhängigkeit: OpenCV.js 4.10 (`@techstark/opencv-js@4.10.0-release.1`), geladen im Hauptthread und im Worker.

## Ablauf

1. **Start:** OpenCV.js laden. Den Worker aus einem Blob mit `WORKER_SRC` starten (er lädt OpenCV per `importScripts`).
2. **Karte laden** (`loadMap`):
   - `map_meta.json` ohne Cache holen. Passt `meta.created` zum Stand in IndexedDB (DB `vps-test`, Store `kv`, Schlüssel `naunyn38-karte-v3`), werden die gespeicherten Daten genommen.
   - Sonst `map_desc.bin`, `map_xyz.bin`, `map_pts.bin`, `pano.jpg` und `edges.png` laden und speichern.
   - Desc und XYZ gehen per `postMessage` an den Worker.
3. **„Kamera und Sensor starten“:**
   - `DeviceOrientationEvent.requestPermission()` (iOS) aufrufen, dann `getUserMedia` mit Rückkamera und 1920×1080 ideal.
   - `requestVideoFrameCallback` liefert `captureTime`, also die Aufnahmezeit des Bildes.
4. **Schleife** (`frame()`, requestAnimationFrame):
   - Kamerabild als Textur zeichnen, darüber die Überlagerung und das HUD.
   - Alle 1,2 s (vor der ersten Ortung alle 0,5 s) `vps()` aufrufen, wenn der Worker frei ist.

## Abgleich (`vps()` → Worker → `solve()`)

**Hauptthread (`vps`):**
- Bild auf 720 px Breite skalieren (`getImageData`, Hochformat ergibt etwa 720×1280).
- Aufnahmezeit `tcap` und die Sensorlage zu `tcap − lag` merken.
- Vorwissen mitgeben, wenn die letzte Ortung weniger als 6 s alt ist: Position, Blickrichtung (aus der Sensorvorhersage) und halber Öffnungswinkel. Der halbe Öffnungswinkel ist die halbe Bilddiagonale plus 10°.

**Worker:**
1. ORB-Merkmale finden (1000, bei wenigen Treffern im letzten Bild 2000).
2. Mit Vorwissen nur Kartenmerkmale verwenden, die im Sichtkegel liegen und 0,5–80 m entfernt sind (sonst alle 69.057). Mindestens 300 Merkmale müssen übrig bleiben, sonst wird die ganze Karte genommen.
3. Abgleich: `BFMatcher` mit Hamming-Abstand, kNN mit k=2, Ratio-Test 0,8. Das ergibt die Paare aus 2D-Bildpunkt und 3D-Kartenpunkt.
4. Ist der Bildwinkel unbekannt oder angefordert, Grobsuche: `solvePnPRansac` (EPNP) über fn = 0,9…2,2, Schrittweite ×1,04, maximiere die Zahl der passenden Punkte; danach feiner ±5 %. Diese Suche ist ungenau, wird nur noch als Startwert genutzt.
5. `solvePnPRansac`: EPNP, 400 Iterationen, Schwelle 4 px, Konfidenz 0,99, keine Verzeichnung.
6. Auf den passenden Punkten mit `solvePnP` (ITERATIVE, Startwert aus RANSAC) verfeinern. Dann den Median-Rückprojektionsfehler berechnen.
7. **Bildwinkel-Schätzung** (`festim`, wenn mindestens 40 passende Punkte): Für fn × 0,88…1,12 in Schritten von 0,01 die Pose verfeinern und den Fehler (Rückprojektion begrenzt auf 4 px, quadriert, summiert) berechnen. Das Minimum wird `fest`.
8. Antwort: R (Welt → Kamera), t, Zahl der passenden Punkte, Rückprojektionsfehler, `fest`, Rechenzeit, Größe des Kartenausschnitts.

**Hauptthread (`solve`):**
- **Bildwinkel:** Werte von `fest` aus guten Ortungen (≥ 40 Punkte, ≤ 3 px) sammeln, höchstens die letzten 40. Ab 5 Werten den Median nehmen und in `localStorage` speichern. Schlüssel: `vps3_focal_<Breite>x<Höhe>`.
- **Pose:** `R_c2l = R^T`, Position `c = −R^T t`.
- **Plausibilität:**
  - Grundbedingung: Rückprojektion ≤ 3,5 px, Höhe 0,3–3,2 m, Abstand zum Ursprung < 70 m.
  - Normale Ortung: mindestens 25 passende Punkte.
  - **Schwache Ortung (neu in 3.3):** 12–24 Punkte, Rückprojektion ≤ 2,5 px. Wird nur übernommen, wenn die letzte Ortung weniger als 8 s alt ist und die neue Position höchstens 1,5 m bzw. die Höhe höchstens 0,5 m von ihr abweicht. Außerdem darf die Drehung höchstens 6° von der Sensorvorhersage abweichen.
- **Position glätten:**
  - Sprung < 1 m: Mischfaktor 0,35 (bei schwacher Ortung 0,2).
  - Sprung ≥ 1 m: erst übernehmen, wenn der nächste Abgleich innerhalb von 0,8 m bestätigt. Sonst Position halten.
  - Letzte Ortung älter als 6 s: neue Position direkt übernehmen.
- **Sensorfusion:** siehe unten.
- **Merkmalszahl:** Unter 50 Paaren arbeitet das nächste Bild mit 2000 Merkmalen, über 120 Paaren wieder mit 1000.
- **Protokoll:** Eintrag in `S.log` schreiben. Alle 3 s sowie bei `pagehide` und `visibilitychange` speichern in `localStorage`, Schlüssel `vps3_log_aktuell`. Beim nächsten Seitenstart wird es zu `vps3_log_letztes`.

## Sensorfusion

Aus `deviceorientation` (α, β, γ) wird zuerst die Gerätelage `Rd = Rz(α) · Rx(β) · Ry(γ)` gebildet. Sie wird um den Bildschirmwinkel gedreht. Dann gilt:

- Kameralage: `R_s = Rd · D` mit `D = diag(1, −1, −1)`. Kameraachsen nach OpenCV: x rechts, y unten, z vorn.
- Die Korrektur `C` bildet die Sensorwelt auf den lokalen Kartenrahmen ab: `C = R_c2l(Ortung) · R_s(tcap − lag)^T`.
- Angezeigte Lage: `R(t) = C · R_s(t − lag)`.
- Normale Nachführung: `C ← slerp(C, C_neu, 0,6)`, bei schwacher Ortung 0,3.
- **Sofort neu setzen (snap):** bei der ersten Ortung, nach einer Sensorpause über 1,5 s, nach `visibilitychange` (verdeckt) oder bei einem Fehler vor der Korrektur über 10°.
- **Lag** (Verzögerung Bild ↔ Sensor):
  - Aus Paaren aufeinanderfolgender Ortungen (jeweils < 3 s auseinander, ≥ 3° Drehung) wird verglichen, ob die relative Drehung laut Bild zur relativen Drehung laut Sensor passt.
  - Gesucht wird L zwischen −50 und 300 ms, in 10-ms-Schritten, nach dem kleinsten Median-Fehler. Das braucht mindestens 8 Paare.
  - Nachgeführt wird mit Faktor 0,3.
  - Startwert: 30 ms, wenn der Browser `captureTime` liefert, sonst 60 ms.
- Sensorverlauf: 30 s Puffer, zwischen den Werten wird per slerp interpoliert.

Die Position kommt nur aus dem Bild. Zwischen zwei Ortungen bleibt sie stehen; es gibt keine Bewegungsschätzung aus Beschleunigungsdaten.

## Überlagerung und HUD

- **Kartenpunkte** (WebGL `POINTS`): Sie werden von der eigenen Position aus projiziert.
  - Nicht gezeichnet werden Punkte näher als 3 m und Bodenpunkte (y < 0,4 m).
  - Größe 30·dpr/z, begrenzt auf 2–4,5·dpr. Farbe von Magenta (nah) bis Cyan (30 m).
- **Kanten / Panorama:** Equirektangulares Bild des Drehvideos, gedreht mit `A^T · R`. Stimmt nur an der Markierung, weil keine Parallaxe berücksichtigt wird.
- **Nadeln:** 8 Messpunkte in 3D, jeweils mit senkrechter Linie ±1,5 m und Entfernung.
- **Gradring:** Horizont in 60 m Entfernung um die eigene Position, mit Strichen alle 5° und Beschriftung alle 15°.
- **Lageplan:** 60 m Ausschnitt. Er zeigt Kartenpunkte in 0,2–2,5 m Höhe als Grundriss, den Rundgang, die Markierung sowie eigene Position und Blickfeld.
- **HUD:** Ortung, passende Punkte, Position, Fehler vor der Korrektur, Bildwinkel, Lag und Median der letzten 20 Werte (ruhig/bewegt; „ruhig“ heißt unter 5°/s).

## CSV-Spalten

`time; ok; pairs; inliers; reproj; px; py; pz; distMarker; posJump; errBefore; rate; lag; yaw; pitch; focalNorm; sensor; applied; warmup; snap; subset; ms; reject; fest; posHeld; posSnap; weak; nfeat`

- `pairs`: Merkmalspaare nach dem Ratio-Test.
- `inliers`: von PnP-RANSAC als passend erkannte Punkte.
- `reproj`: Median-Rückprojektionsfehler in px.
- `px`/`py`/`pz`: Position im lokalen Rahmen, m.
- `errBefore`: Winkel zwischen der Sensorvorhersage und der neuen Ortung, in Grad. Das ist das **Hauptmaß für die AR-Genauigkeit**.
- `rate`: Drehgeschwindigkeit laut Sensor, °/s.
- `focalNorm`: f/Bildbreite.
- `subset`: Zahl der Kartenmerkmale, gegen die verglichen wurde.
- `ms`: Zeit vom Bildgreifen bis zum Ergebnis.
- Dezimalkomma, Trennzeichen Semikolon.

## Bekannte technische Eigenheiten

- OpenCV.js hat `solvePnP`, `solvePnPRansac` und `Rodrigues`, aber **kein `undistortPoints`**. Deshalb arbeitet die Seite ohne Verzeichnung.
- Ein Speicherleck vermeidet man nur, indem jedes `cv.Mat` und jeder Vector mit `.delete()` freigegeben wird.
- iOS Safari: `requestPermission` muss in der Klick-Behandlung aufgerufen werden. Auf dem iPhone ist die Seite noch ungetestet.
- Der Share-Server liefert HTML mit Browser-Cache aus. Für eine neue Version die URL mit `?v=…` öffnen.

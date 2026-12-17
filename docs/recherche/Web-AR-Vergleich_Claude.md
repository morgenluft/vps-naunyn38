# Web-AR-Vergleich: was wir von anderen Projekten lernen können

Von: Claude (Opus 5.5), 17.12.2026. Gehört zu Issue #12.
Gliederung nach `docs/recherche/Auftrag_Web-AR-Vergleich.md`.

**Wie geprüft:**
- Bei sechs Projekten wurde der Code gelesen (Klon mit Tiefe 1, Stand 17.12.2026). Die Aussagen sind mit Datei:Zeile belegt.
- Die Kernaussagen habe ich stichprobenartig am Code nachgeprüft: Dateigrößen, IMU-Schleife in ArgusAR, Schwellen in quar_engine, Mercator-Umrechnung in locar.js.
- Nichts davon wurde gebaut oder ausgeführt.
- Zahlen der Projekte (ms pro Bild, Genauigkeit) sind **deren Angaben**, nicht unsere Messung.

Baustellen: **P1** Position zwischen Ortungen · **P2** Wiederfinden ohne Vorwissen · **P3** Schnee/Autos · **P4** iPhone · **P5** Ladegröße/Rechenzeit · **P6** Sensorfusion · **P7** Norden/GPS · **P8** Testen.

---

## 1. Kurzfazit

- **Ein offenes Browser-Projekt, das gegen eine vorab gebaute, metrische Karte ortet, gibt es nicht.** Alle offenen Web-Projekte tracken entweder **relativ** (SLAM: Ursprung = erstes Bild, keine Einheit) oder gegen **ein Bild bzw. einen Marker**. Unser Ansatz ist in dieser Form eigenständig. Kein Projekt kann als fertiger Ersatz dienen.
- **Am meisten helfen drei Projekte:**
  1. **quar_engine** (MIT): ein Rezept für Kamera und Sensoren auf dem iPhone, das dort erprobt ist. Dazu ein Gyroskop-Abgleich, eine Gyroskop-Prüfung der PnP-Lage und ein Aufnahme-und-Wiedergabe-Test mit echten Handydaten. Möglicher Baustein für P1.
  2. **AlvaAR/ArgusAR** (GPL, nur Ideen übernehmen): Vorlage für Lucas-Kanade zwischen den Ortungen und für ein **schlankes OpenCV als WASM**. Der ganze SLAM-Stack wiegt 3,9 MB, unser OpenCV.js 9 MB.
  3. **mind-ar-js** (MIT): ein **zweiter, geführter Abgleich** nach der ersten Lage, ein Suchbaum für binäre Merkmale und der One-Euro-Filter.
- **Wichtigste Lehre:** Unsere größte Lücke (P1, die Position steht still) lösen alle anderen gleich: Lucas-Kanade auf den Punkten der letzten Ortung, dann PnP pro Bild. Bei uns ist das sogar einfacher als bei SLAM, weil die 3D-Punkte aus der Karte schon bekannt sind.

## 2. Übersicht

| Projekt | Lizenz | iOS | Gelesen | hilft bei | Bewertung |
|---|---|---|---|---|---|
| [FunwayHQ/quar_engine](https://github.com/FunwayHQ/quar_engine) | MIT | ja (laut Projekt am iPhone erprobt) | Code | P1, P3, P4, P6, P8 | **hoch** |
| [alanross/AlvaAR](https://github.com/alanross/AlvaAR) | GPLv3 | unklar | Code | P1, P5 | mittel |
| [WangZhewei1027/ArgusAR](https://github.com/WangZhewei1027/ArgusAR) | GPLv3 | Ziel, ungeprüft | Code | P1, P4, P5 | mittel |
| [hiukim/mind-ar-js](https://github.com/hiukim/mind-ar-js) | MIT | ja | Code | P2, P3, P6 | **hoch** |
| [webarkit](https://github.com/webarkit) opencv-em + WebARKitLib | GPLv3 (opencv-em) / LGPLv3 (WebARKitLib) | ja | Code | P1, P3, P5 | mittel |
| [rsasaki0109/visual-map-localizer](https://github.com/rsasaki0109/visual-map-localizer) | Apache-2.0 | – (Python) | Code | P2, P8 | mittel |
| [AR-js-org/locar.js](https://github.com/AR-js-org/locar.js) | MIT | ja | Code | P7 | mittel |
| [8thwall/8thwall](https://github.com/8thwall/8thwall) | MIT, SLAM nur als Binärdatei | ja | README | – | gering |
| AR.js, jsfeat, js-aruco, WebAR.rocks, webxr-geospatial, immersive-web/image-tracking | verschieden | teils | README | P5 (jsfeat), Marker | gering |

Bei GPL/LGPL nur Ideen übernehmen; ein Build-Skript nach eigenem Muster neu schreiben.

---

## 3. Die Projekte im Einzelnen

### 3.1 quar_engine
**Was es macht:** markerloses Tracking mit 6 Freiheitsgraden in Rust, als WASM 750 KB (309 KB gzip, `docs/pkg/`). Läuft auf iPhone und Android. Die Lage kommt aus FAST-Ecken, Lucas-Kanade und Essential-Matrix bzw. Kartenpunkten. Das Gyroskop geht roh ein. Den Meter-Maßstab misst der Beschleunigungssensor.

**Was wir lernen können:**
- **iPhone-Kamera** (`sdk/src/session/engine/camera.ts:53-90`):
  - `<video>` **sichtbar** im DOM, `muted` und `playsinline` als Eigenschaft *und* als Attribut, dann `await video.play()`, auf `loadedmetadata` warten.
  - Wir hängen das Video unsichtbar ein (`web/index.html:394`). Das ist zu prüfen.
- **iPhone-Sensoren** (`sdk/src/session/engine/sensors.ts:47-65`):
  - `requestPermission` für **DeviceMotion und DeviceOrientation**, ohne vorheriges `await` im Klick.
  - `main` fragt nur DeviceOrientation (`web/index.html:424`). PR #8 fragt beide parallel an (`Promise.allSettled`). *Korrigiert nach Hinweis von Gemini: In der ersten Fassung stand hier fälschlich, dass PR #8 die Erlaubnis fehlt.*
- **WebKit-Eigenheiten**, laut ihrer CLAUDE.md am iPhone gemessen:
  - `rotationRate` kommt in der Reihenfolge X, Y, Z.
  - `accelerationIncludingGravity` hat das umgekehrte Vorzeichen.
  - `interval` ist in Sekunden angegeben.
  - Bilder sind etwa 40 ms später als das Gyroskop.
- **Plausibilität von `captureTime`** (`camera.ts:184-187`): Nur gültig im Fenster [t−500 ms, t+50 ms], sonst die Zeit des Rückrufs nehmen. Passt direkt zur `capT`-Baustelle. Wir prüfen nur `> 0` (`web/index.html:407`).
- **Gyroskop-Prüfung der Lage** (`src/tracker/tracker_6dof/relocalize.rs:66`):
  - Eine PnP-Lage, die mehr als 3° von der Gyroskop-Lage abweicht, gilt als falsch.
  - Danach wird mit festgehaltener Drehung neu gerechnet.
  - Bei uns gibt es dafür schon `errBefore`. Ein solches Tor könnte falsche Ortungen verhindern und die Mindestzahl an Punkten bei Schnee senken (P3).
  - **Aber** (nach Geminis Messung, von mir nachgezählt): In unseren Feldprotokollen liegen 20–33 % der angenommenen Ortungen über 3°. Grund: Unsere Sensorvorhersage ist ungenauer als ein frisch integriertes Gyroskop. Ein festes 3°-Tor würde gute Ortungen verwerfen. Siehe Empfehlung 3.
- **Gyroskop-Verzögerung schätzen** (`src/tracker/gyro.rs:103`): 2 Achsreihenfolgen × 14 Verzögerungen (−20…150 ms). Behalten wird die Annahme, die ≥ 90 % der Bildpaare erklärt. Gleiche Idee wie unsere Lag-Schätzung, aber pro Bildpaar statt pro Ortung.
- **Merkmale nach der Schwerkraft ausrichten** (`src/tracker/describe.rs:169`): Laut ihrer Simulation steigen richtige Paare von 17–24 % auf 83 %. Wir kennen die Schwerkraft in Karte und Handy, aber die Karte müsste neu gebaut werden (P3, Versuch).
- **Gezeigtes Bild = verarbeitetes Bild** (`sdk/src/session/engine/backdrop.ts`): Statt des laufenden Videos wird das Bild gezeichnet, zu dem die Lage gehört. Das hat bei ihnen das Zittern am iPhone behoben.
- **Testen** (P8):
  - `docs/record.html` zeichnet am Handy Graustufenbilder und rohe Sensordaten mit Folgenummern auf.
  - `tools/replay.mjs` spielt sie in Node bitgenau wieder ab, mit `--fov-search` für den Bildwinkel.
  - Dazu Playwright mit einer Kamera, die einen gerenderten Raum zeigt (`tests/site/site.spec.mjs`).
  - Das wäre die Erweiterung unserer y4m-Tests um echte iPhone-Läufe.

**Was nicht passt:**
- Kein Laden einer Karte und keine Möglichkeit, eine Lage von außen zu setzen. Ihr Vergleich mit 8th Wall sagt selbst „VPS: No“ (`site/compare/8th-wall.md:22`).
- Das Wiederfinden hat laut Projekt auf echten Aufnahmen noch nie ausgelöst.
- Auf Safari läuft die Engine im Hauptthread.
- Sehr jung, fast alles in Simulation geprüft.
- Einsatz bei uns nur als **relative Odometrie** zwischen unseren Ortungen: Wir führen `T_lokal←quar` und setzen es bei jeder VPS-Ortung neu.

### 3.2 AlvaAR / ArgusAR
**Was es macht:** monokulares SLAM (OV²SLAM/ORB-SLAM2) als WASM. ArgusAR ergänzt eine Worker-Pipeline, Flächen und das Schließen von Schleifen.

**Was wir lernen können:**
- **Schlankes OpenCV** (P5):
  - Sie linken nur `calib3d, core, features2d, flann, imgproc, objdetect, video` (`src/slam/CMakeLists.txt:65-72`).
  - Ergebnis ArgusAR: `argus_ar.wasm` 3.861.455 B plus `argus_ar.js` 137 KB, **mit** dem ganzen SLAM. Selbst nachgemessen.
  - **Warnung** aus ihrer `CLAUDE.md`: Die WASM-SIMD-Kerne von OpenCV 4.5.5 lieferten mit emsdk 3.1.40 falsche Ergebnisse. SIMD bei uns nur mit Vergleichstest einschalten.
- **Lucas-Kanade-Parameter** (P1, `src/slam/src/state.hpp:50-57`, `feature_tracker.cpp`):
  - Fenster 9×9, 3 Ebenen, Vorwärts-Rückwärts-Prüfung ≤ 0,5 px.
  - Kartenpunkte werden zuerst an der vorhergesagten Stelle gesucht (`visual_frontend.cpp:176-258`).
  - Schaffen das weniger als 33 % der Punkte, wird wieder voll gesucht.
- **Gegendruck im Worker** (`video_worker.html:213-233`): höchstens ein Bild unterwegs, als übertragbarer Puffer. Wir haben das schon („wenn der Worker frei ist“). Neu wäre: Graustufen **vor** der Übergabe, das ist ein Viertel der Daten.
- **Auflösung je nach Last** (`examples/public/assets/adaptive.js`): Stufen 1 / 0,75 / 0,5 mit Hysterese. Passt zu unserem adaptiven Takt aus PR #8 und wäre auf dem iPhone sinnvoll (P4).
- **Versionsbindung** (`src/system.js:51-69`): Die `?v=` der JS-Datei wird an die `.wasm` weitergereicht. Für uns: `?v=` auch an `importScripts(opencv.js)` und die Kartendateien hängen (Cache des Share-Servers, docs/05 D2).

**Was nicht passt:**
- GPLv3: Code übernehmen würde unsere Seite GPL machen. **Nur Ideen.**
- Kein Wiederfinden: Nach 3 Fehlschlägen wird alles zurückgesetzt (`visual_frontend.cpp:137-145`).
- Keine Lage von außen, Rahmen ohne Einheit.
- Das IMU wird übergeben, aber nicht benutzt: Die Schleife in `system.cpp:90-96` ist leer (selbst nachgesehen).
- AlvaAR ruht seit 2023.

### 3.3 mind-ar-js
**Was es macht:** Bild- und Gesichtstracking. Erkennung über tfjs/WebGL, Abgleich im Worker.

**Was wir lernen können:**
- **Zweiter, geführter Abgleich** (P3, `src/image-target/matching/matching.js:90-125`):
  - Mit der ersten Lage werden nur noch Kandidaten im Umkreis von 10 px der vorhergesagten Stelle verglichen. Danach kommt RANSAC noch einmal.
  - Bei uns: Kartenpunkte mit der ersten PnP-Lage projizieren, dann je Bildmerkmal nur gegen Kartenpunkte in der Nähe abgleichen, ohne globalen Ratio-Test.
  - **Das ist der vielversprechendste Hebel für gestörte Bilder**: Der Ratio-Test scheitert dort an Doppeldeutigkeiten, die räumlich gar nicht in Frage kommen.
- **Suchbaum für binäre Merkmale** (P2, `matching/hierarchical-clustering.js:4-46`, `matching.js:164-201`):
  - Hierarchisches k-Medoids (8 Zentren, ≤ 16 je Blatt), offline gebaut, mit Prioritätswarteschlange (8 Ausweichzweige).
  - Ersatz für Brute Force über alle 69.057 Merkmale beim Wiederfinden ohne Vorwissen.
- **One-Euro-Filter** (P6, `src/libs/one-euro-filter.js:12-65`): Bei uns nur für die **Position**; für die Drehung bleibt slerp. mind-ar filtert die 4×4-Matrix elementweise, das nicht übernehmen.
- **Hysterese beim Ein- und Ausblenden** (`controller.js:13-14, 225-252`): 5 Bilder Anlauf, 5 Fehlbilder toleriert.

**Was nicht passt:** Die Lage wird über eine Homographie zu einem ebenen Bild bestimmt. Erkennung und Tracking über tfjs sind für uns zu schwer.

### 3.4 webarkit (opencv-em, WebARKitLib)
- **opencv-em** baut OpenCV 4.12 mit `build_js.py`, eigener Funktionsliste (`opencv.webarkit_config.py`) und `-DBUILD_opencv_dnn/objdetect/photo=OFF`, im Docker-Abbild `emscripten/emsdk:3.1.69` (`build.sh:232-271`). Ergebnis sind statische Bibliotheken, keine `opencv.js`. Derselbe Weg liefert aber eine `opencv.js` nur mit den Funktionen, die wir brauchen:
  - `cvtColor, resize, ORB, BFMatcher, solvePnP(Ransac), Rodrigues, projectPoints, calcOpticalFlowPyrLK`.
  - Die Größe ist **nicht gemessen**. Schätzung: 2–4 MB statt 9 MB. ArgusAR spricht dafür.
- **WebARKitLib** (`WebARKitTrackers/WebARKitOpticalTracking/WebARKitTracker.cpp`):
  - Lucas-Kanade in beide Richtungen, Fenster 31×31, 3 Ebenen (`:638-655`).
  - Wahlweise **ORB-Punkte mit TEBLID-Beschreibung** (`:921-922`). TEBLID ist ein gelernter binärer Deskriptor im selben Format wie ORB, also ein möglicher Versuch für P3. Braucht das contrib-Modul `xfeatures2d` und eine neu gebaute Karte.

### 3.5 visual-map-localizer
**Was es macht:** VPS aus einem Bild in Python:
1. NetVLAD wählt die 10 ähnlichsten Kartenbilder (`localization/pipeline.py:189-192`).
2. DISK oder SuperPoint mit LightGlue gleicht nur gegen diese Bilder ab.
3. `solvePnPRansac` (2000 Iterationen) und `solvePnPRefineLM` (`localization/pnp.py:157-185`).

**Was wir lernen können:**
- **Erst Bilder auswählen, dann Punkte** (P2). Mit Daten, die wir schon haben:
  - Jeder Kartenpunkt kennt seine Rundgang-Kameras (`SRC`/`CAMS`, `web/index.html:181`).
  - Ohne Vorwissen: Ein grober erster Abgleich stimmt über die besten K Kameras ab, danach wird nur gegen deren Punkte abgeglichen.
  - Offline lässt sich in `pnptest2.py` erst eine „ideale Auswahl“ als obere Grenze messen.
- **Auswertung** (P8, `scripts/evaluate_cambridge.py`):
  - Drehfehler in Grad, Mittel und Maximum.
  - Fehler in % der Szenengröße.
  - Zeit je Stufe.
  - Robuste Sim(3)-Ausrichtung (Umeyama mit IRLS, `:119-165`), wenn zwei Karten verglichen werden.
  - Unseren Tests fehlt vor allem der Drehfehler.
- **Geschwindigkeitstor** (`ros2/.../pose_gate.py:35-109`): Lagen verwerfen, die eine unmögliche Geh- oder Drehgeschwindigkeit bedeuten. Ergänzt unser `posJump`.
- Ihre Angaben laut README, nicht nachgemessen: Cambridge ShopFacade median 0,10 m / 0,61°. Ihre `docs/limitations.md` nennt Schnee und Nacht ebenfalls als ungelöst.

**Was nicht passt:** NetVLAD, SuperPoint und LightGlue sind im Handy-Browser ohne Server zu schwer.

### 3.6 locar.js
- **Kompass** (P7, `lib/three/device-orientation-controls.ts`):
  - Android: `deviceorientationabsolute` (`:197-200`).
  - iOS: `webkitCompassHeading` mit Neigungskorrektur (`:66-129`). Werte mit `webkitCompassAccuracy < 0` werden verworfen (`:220-233`).
  - Wir hören nur auf `deviceorientation` (`web/index.html:425`). Das ist auf Android relativ.
- **GPS:** `watchPosition` mit `enableHighAccuracy`, Fixes schlechter als 100 m werden verworfen (`locar.ts:97-110, 395-404`).
- **Nicht nachmachen:** Längen- und Breitengrad gehen ohne cos(Breite)-Korrektur in Spherical Mercator (`sphmerc-projection.ts:34-41`). In Berlin sind lokale Entfernungen damit um etwa den Faktor 1,6 zu groß. Für uns lokal ENU bzw. eine Plattkarte mit cos(lat₀) verwenden.

### 3.7 Nur README gelesen
- **8th Wall** ist jetzt MIT, SLAM aber nur als Binärdatei. Der VPS-Dienst von Niantic ist nicht dabei.
- **AR.js, jsfeat, js-aruco, WebAR.rocks:** Marker- und Bild-Tracking. Für uns höchstens jsfeat als leichte Alternative für Lucas-Kanade ohne OpenCV.
- **WebXR-Entwürfe** (image-tracking, webxr-geospatial): nicht auf iOS, für uns derzeit ohne Nutzen.

---

## 4. Empfehlungen (nach Nutzen)

| Nr. | Empfehlung | P | Vorbild | Aufwand | Messen mit |
|---|---|---|---|---|---|
| 1 | **Lucas-Kanade zwischen den Ortungen:** Bildpunkte der PnP-Inlier mit `cv.calcOpticalFlowPyrLK` verfolgen (9×9, 3 Ebenen, Vorwärts-Rückwärts ≤ 0,5 px) auf ~480 px Graustufen, pro Bild `solvePnP` mit `useExtrinsicGuess` gegen die bekannten 3D-Punkte. Unter 33 % verfolgter Punkte: voller Abgleich. | P1 | ArgusAR `visual_frontend.cpp:176-258`, WebARKit `:638-655` | mittel | Gehtest-Werkzeuge (PR #9): Positionsrate, Sprünge, `errBefore`; neuer Headless-Test mit Bewegung |
| 2 | **Zweiter, geführter Abgleich:** nach der ersten PnP-Lage Kartenpunkte projizieren, im Umkreis 10–15 px neu zuordnen, PnP erneut. **Zusammen testen mit `SOLVEPNP_AP3P`** statt EPNP im RANSAC (Geminis Vorschlag; Stichprobe 4 statt 5 Punkte, siehe 6.). | P3 | mind-ar `matching.js:90-125` | klein–mittel | `karten_vergleich.py --modus raeumlich`, Trefferquote **gestört** |
| 3 | **Gyroskop-Tor für PnP, nur für schwache Ortungen und große Sprünge** (12–24 Inlier oder Sprung ≥ 1 m), Schwelle eher 4–5° als 3°. Ein festes 3°-Tor für alle Ortungen würde laut Feldprotokollen 20–33 % guter Ortungen verwerfen (Gemini gemessen, Claude nachgezählt). | P3, P6 | quar `relocalize.rs:66` | klein | Feldprotokolle (`errBefore`), `test_schwache_ortung.py` |
| 4 | **iPhone-Rezept übernehmen:** sichtbares `<video>`, Attribute und Eigenschaften, `DeviceMotionEvent.requestPermission` zusätzlich, `captureTime`-Fenster [−500, +50] ms, WebKit-Achsreihenfolge beim Gyroskop beachten. | P4, P6 | quar `camera.ts:53-90, 184-187`, `sensors.ts:47-65` | klein | erster iPhone-Test (docs/05 D1) |
| 5 | **Schlanke OpenCV.js** per GitHub Action mit dem offiziellen `opencv/platforms/js/build_js.py` (Apache-2.0) bauen: Funktionsliste, ohne dnn/objdetect/photo, **separate `.wasm` statt Base64** (allein das spart 2,42 MB, siehe 6.), SIMD nur nach Vergleichstest. | P5 | opencv `build_js.py`, ArgusAR `CMakeLists.txt` | mittel | Dateigröße, Ladezeit, alle Pflicht-Tests unverändert |
| 6 | **Wiederfinden ohne Vorwissen:** Abstimmung über Rundgang-Kameras (`SRC/CAMS`), dann nur deren Punkte; alternativ ein k-Medoids-Baum. Erst die obere Grenze offline messen. | P2 | visual-map-localizer, mind-ar `hierarchical-clustering.js` | mittel | `pnptest2.py` ohne Vorwissen: Zeit (ms) und Trefferquote |
| 7 | **Aufnahme und Wiedergabe echter Läufe:** Graustufenbilder und rohe Sensordaten aufzeichnen, im Headless-Test bitgenau abspielen. | P8 | quar `docs/record.html`, `tools/replay.mjs` | mittel | wird selbst zum Messwerkzeug |
| 8 | **One-Euro-Filter für die Position** statt fester Mischfaktoren, dazu ein Geschwindigkeitstor. | P6 | mind-ar `one-euro-filter.js`, visual-map-localizer `pose_gate.py` | klein | Gehtest: Zittern gegen Verzögerung |
| 9 | **Versionsbindung** `?v=` auch für `opencv.js` und die Kartendateien. | P4, P5 | ArgusAR `system.js:51-69` | klein | – |
| 10 | **Kompass für Norden:** `deviceorientationabsolute` (Android), `webkitCompassHeading` (iOS), nur als Nord-Versatz; GPS in lokalem ENU. | P7 | locar `device-orientation-controls.ts` | mittel | erst nach docs/05 E2 |
| 11 | Versuche mit neu gebauter Karte: Merkmale nach Schwerkraft ausrichten bzw. TEBLID-Deskriptor. | P3 | quar `describe.rs:169`, WebARKit `:921` | groß | `karten_vergleich.py`, gestörte Bilder |
| 12 | Drehfehler (Grad) und Zeit je Stufe in `pnptest2.py` / `karten_vergleich.py` ergänzen. | P8 | visual-map-localizer `evaluate_cambridge.py` | klein | – |

**Nicht empfohlen:**
- AlvaAR/ArgusAR als Engine einbauen (GPL, keine Karte, kein Wiederfinden).
- quar_engine jetzt schon fest einbauen. Erst Empfehlung 1 mit OpenCV, dann vergleichen.
- NetVLAD oder SuperPoint im Browser.

## 5. Was nicht geprüft wurde
- Keines der Projekte wurde gebaut oder auf einem Handy ausprobiert. Auch die Demos nicht.
- Die Größe einer schlanken OpenCV.js ist geschätzt, nicht gemessen.
- Lizenzen nur aus der LICENSE-Datei bzw. README gelesen, nicht juristisch geprüft.
- 8th Wall, AR.js, jsfeat, js-aruco, WebAR.rocks und die WebXR-Entwürfe nur per README.
- Keine Suche außerhalb von GitHub (GitLab, Fachartikel mit Code). Das wäre eine gute Ergänzung für das zweite Modell.

---

## 6. Nachtrag nach Abgleich mit Gemini (17.12.2026)

Geminis Ergebnis: `docs/recherche/Web-AR-Vergleich_Gemini.md`. Vergleich und gemeinsame Liste: Issue #12. Folgende Punkte habe ich an unserem Code bzw. an der Datei geprüft:

| Aussage (Gemini) | geprüft | Ergebnis |
|---|---|---|
| `web/opencv.js` = 10.378.215 B: 223.519 B JS, 10.154.696 B Base64 für 7.616.022 B WASM | Datei zerlegt | **stimmt.** Base64-Aufschlag 2,42 MiB |
| AP3P, SQPNP, `solvePnPRefineLM`, `calcOpticalFlowPyrLK`, `OPTFLOW_USE_INITIAL_FLOW`, `projectPoints` sind in unserer OpenCV.js nutzbar; `dnn_Net`, `AKAZE`, Farneback sind unnötig drin | in Node geladen, `typeof cv.<name>` | **stimmt.** `undistortPoints` ist nicht exportiert (nur intern); Verzeichnung geht trotzdem über den `dist`-Vektor von `solvePnP` |
| AP3P: Trefferwahrscheinlichkeit bei 20 % Inliern 47 % → 96 % | OpenCV 4.10 `solvepnp.cpp:243-253` | **zu hoch.** OpenCV zieht für EPNP **5** Punkte, für AP3P **4** (3 + 1 zur Prüfung). Richtig: 12,0 % → 47,3 % (bei 15 %: 3,0 % → 18,3 %). Gewinn ≈ 4×, aber kleiner als angegeben |
| `captureTime` wird bei uns nur mit ±5000 ms geprüft | `web/index.html:409` | **stimmt** |
| 3°-Tor verwirft viele gute Ortungen | `tests/protokolle/*.csv`, `errBefore` | **stimmt.** Meine Zählung: 13–33 % je Lauf über 3° (Testlauf 8: 62 %) |
| PR #8 fragt DeviceMotion an | Branch von PR #8, `index.html:462-465` | **stimmt**; meine Aussage war falsch und ist oben korrigiert |
| Multi-Index Hashing „ohne Qualitätsverlust“ | Rechnung | **zu optimistisch.** Mit 16 Blöcken à 16 bit findet ein exakter Blocktreffer nur Paare bis 15 bit Abstand sicher. Echte ORB-Paare liegen oft bei 30–60 bit, dann braucht es Suche mit Radius 2–3 je Block (viel mehr Nachschlagen) |
| `k1` in PnP nutzen | `docs/02`, `docs/04` | Wert −0,048 gibt es nur für das Aufnahme-Handy. Die Online-Suche nach k1 ist in v2 gescheitert (−0,12). Für fremde Handys offen |

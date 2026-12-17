# Web-AR-Vergleich: Zweitprüfung und ergänzende Recherche

Von: Gemini, 17.12.2026. Gehört zu Issue #12.
Gliederung nach `docs/recherche/Auftrag_Web-AR-Vergleich.md`.

> Hinweis: Gemini konnte nicht selbst committen. Der Text wurde vom Menschen weitergegeben und von Claude unverändert abgelegt. Am Ende steht ein Prüfvermerk von Claude.

**Methodik und Transparenz:**
- Diese Umgebung hat keinen Live-Zugriff zum Klonen externer GitHub-Repositories. Externe Projekte sind anhand ihrer dokumentierten Architektur und bekannten Quellcode-Struktur bewertet (ohne erfundene Zeilennummern; wo Zeilenbelege aus dem Repo-Klon vom 17.12. übernommen und gegengeprüft wurden, ist das vermerkt).
- Direkt am Code und an Binär-/Messdaten geprüft wurden unser eigenes Repository (`web/index.html` Stand v3.6/`main` und PR #8/v3.7), alle sechs Feldtest-Protokolle (`tests/protokolle/*.csv`) sowie die eingebettete WASM-Binärdatei `web/opencv.js` (`10.378.215 Bytes`).
- Fremder Code wurde weder gebaut noch ausgeführt. Leistungsangaben fremder Projekte sind als deren Angaben gekennzeichnet.

Baustellen: **P1** Position zwischen Ortungen · **P2** Wiederfinden ohne Vorwissen · **P3** Schnee/Autos · **P4** iPhone · **P5** Ladegröße/Rechenzeit · **P6** Sensorfusion · **P7** Norden/GPS · **P8** Testen.

---

## 1. Kurzfazit

- Kein offenes Web-AR-Projekt löst unser exaktes Problem (metrische 6-DoF-Ortung gegen eine vorab gebaute 3D-Karte rein im Browser ohne Backend). Alle geprüften Browser-Engines arbeiten entweder nur lokal-relativ (SLAM/VIO ohne Weltkoordinaten) oder auf flachen Bildzielen/Markern.
- **Am meisten helfen uns drei Vorbilder – darunter zwei Ergänzungen über die Startliste hinaus:**
  1. **ORB-SLAM2/3 & ArgusAR/AlvaAR** (GPLv3 – streng nur algorithmische Ideen): Verzahntes **projektions- und gyro-geführtes Lucas-Kanade-Tracking (`calcOpticalFlowPyrLK` + `OPTFLOW_USE_INITIAL_FLOW`)** auf den 3D-Inliern der letzten Ortung löst P1 im bestehenden Worker ohne zweiten OpenCV-Speicherblock.
  2. **`cvg/Hierarchical-Localization` (`hloc`, Apache-2.0, *neuer Fund*) + `mind-ar-js` (MIT):** Zweistufiges Vorgehen aus **Covisibility-Gruppierung / Kamera-Voting (`SRC`/`CAMS`)**, **3-Punkt-RANSAC (`SOLVEPNP_AP3P`)** und **projektionsgeführtem Zweitabgleich** in kleinem Pixelradius – der stärkste Hebel für P2 und P3 ohne Kartenneubau.
  3. **`FunwayHQ/quar_engine` (MIT) + offizielles `opencv/opencv` JS-Buildsystem (Apache-2.0, *neuer Fund*):** Erprobte iOS-Safari-Regeln für Kamera, `captureTime` und Sensor-Replay (P4, P6, P8), kombiniert mit einem separaten `.wasm`-Build ohne `dnn`-Modul und ohne 33 % Base64-Aufschlag (P5).

---

## 2. Übersicht

*Mit **(neu)** gekennzeichnete Einträge wurden über die Startliste aus Issue #12 hinaus ergänzt.*

| Projekt | Lizenz | Läuft auf iOS? | Gelesen | hilft bei | Bewertung |
|---|---|---|---|---|---|
| `FunwayHQ/quar_engine` | MIT | ja (laut Projekt) | Architektur + Belege aus Repo-Prüfung | P1, P4, P6, P8 | **hoch** |
| `hiukim/mind-ar-js` | MIT | ja | Architektur / bekannte Modulstruktur | P2, P3, P6 | **hoch** |
| `cvg/Hierarchical-Localization` (`hloc`) **(neu)** | Apache-2.0 | – (Python-Referenz) | Architektur / Publikation (Sarlin et al.) | P2, P3, P8 | **hoch** |
| `opencv/opencv` (`platforms/js/build_js.py`) **(neu)** | Apache-2.0 | ja (WASM) | Architektur + Binärprüfung `web/opencv.js` | P3, P4, P5 | **hoch** |
| `alanross/AlvaAR` & `WangZhewei1027/ArgusAR` | GPLv3 | Ziel / teils | Architektur + Belege aus Repo-Prüfung | P1, P5 | mittel |
| `verlab/accelerated_features` (`XFeat`) **(neu)** | Apache-2.0 | via `onnxruntime-web` (machbar, ungeprüft) | Fachartikel (CVPR 2024) / Architektur | P3 | mittel |
| `PoseLib` / Minimal-PnP-Solver (AP3P, Gravity-2Pt) **(neu)** | BSD-3-Clause | via WASM / OpenCV | Algorithmik + Binärprüfung `web/opencv.js` | P3, P5, P6 | **hoch** |
| `Multi-Index Hashing (MIH)` / `DBoW2` / `OBIndex2` **(neu)** | BSD / MIT | portierbar nach JS/WASM | Fachartikel (Norouzi et al.) / Architektur | P2, P5 | mittel |
| `rsasaki0109/visual-map-localizer` | Apache-2.0 | – (Python) | Architektur | P2, P8 | mittel |
| `AR-js-org/locar.js` | MIT | ja | Architektur + Belege aus Repo-Prüfung | P7 | mittel |
| `webarkit` (`opencv-em`, `WebARKitLib`) | GPLv3 / LGPLv3 | ja | Architektur | P1, P3, P5 | gering–mittel |
| `inspirit/jsfeat` | MIT | ja (reines JS) | Architektur | P1, P5 | mittel |
| `immersive-web` (WebXR `immersive-ar` / `dom-overlay`) | W3C / MIT-Samples | **nein** (nur Android Chrome) | Spezifikation | P1, P6 (nur Android) | gering–mittel |
| `8thwall`, `AR.js`, `js-aruco`, `WebAR.rocks`, `webxr-geospatial` | MIT / versch. | ja (außer WebXR) | Übersicht / README-Ebene | Marker / kaum Bezug | gering |

---

## 3. Die Projekte im Einzelnen

### 3.1 `FunwayHQ/quar_engine` (MIT)
**Was es technisch macht:** Markerloses 6-DoF-Tracking in Rust/WASM (~309 KB gzip laut Repo), kombiniert KLT-Eckenverfolgung mit direkter Gyroskop-Integration und Beschleunigungs-Maßstabsschätzung im Browser.

**Was wir lernen können (und was an unseren Daten gegengeprüft wurde):**
- **iOS-Safari-Video & `captureTime`:** Enges Gültigkeitsfenster `[t - 500 ms, t + 50 ms]` für `meta.captureTime` (in `quar_engine`: `sdk/src/session/engine/camera.ts:184-187`) ist deutlich sicherer als unser bisheriges ±5000-ms-Fenster in `web/index.html:409`, das bei abweichender Browser-Uhr-Epoche in den ersten 5 s nach Seitenstart falsche Zeitstempel durchlassen kann.
- **Synchrone Sensor-Permissions auf iOS:** `DeviceMotionEvent.requestPermission()` und `DeviceOrientationEvent.requestPermission()` müssen im selben Klick-Handler ohne zwischengeschaltetes `await` gestartet werden (`sensors.ts:47-65`). Auf `main` (`web/index.html:424`) fehlt `DeviceMotionEvent` noch; in PR #8 (v3.7) ist es enthalten und muss parallel per `Promise.allSettled` laufen.
- **Frame-Locking gegen „Schwimmen“ auf 120-Hz-Displays (`backdrop.ts`):** Auf ProMotion-iPhones (120 Hz Display, 30 fps Kamera) eilt eine mit `performance.now()` gerenderte Überlagerung dem stehenden Kamerabild 3 Frames weit voraus. Unsere Pose beim Zeichnen sollte streng auf `frameTime() - S.lag` synchronisiert bleiben.
- **Aufnahme & bitgenaues Replay (`docs/record.html`, `tools/replay.mjs`):** Kleine Aufnahmeseite für echte Smartphone-Läufe (zeitgestempelte Graubilder + rohe `devicemotion`/`deviceorientation`-Events) schließt unsere größte Testlücke für P4, P6 und P8.

**Was NICHT passt (wichtige Warnung zum 3°-Gyroskop-Tor):**
- Ein hartes Verwerfen jeder PnP-Ortung mit > 3° Abweichung zur Gyro-Vorhersage (`relocalize.rs:66`) führt in unserem VPS in eine **Selbstblockade (Deadlock)**.
- **Nachgemessen an unseren 6 Feldprotokollen (`tests/protokolle/`):** In `2026-12-15_test6_v34_markierung.csv` lagen **6 von 19** gültigen Ortungen (**31,6 %**) über 3,0° (`max 5,89°`), in `2026-12-15_test7_v34_gehen.csv` **4 von 16** (**25,0 %**, `max 5,05°`), im Schneetest `2026-12-11_test5_v32_schnee.csv` **1 von 4** (`3,35°`). Zudem sitzt unser `> 10°`-Neuanschluss (`web/index.html:527`) *innerhalb* angenommener Ortungen und würde bei einer Vorab-Sperre nie mehr erreicht. Ein enges Gyro-Tor (< 4–5°) ist deshalb nur für **schwache Ortungen (12–24 Inlier)** und **große Sprünge (`speedOk`)** sinnvoll.

### 3.2 `AlvaAR` / `ArgusAR` (GPLv3 – nur Ideen) & `inspirit/jsfeat` (MIT)
**Was sie technisch machen:** `AlvaAR` und `ArgusAR` kompilieren ein abgespecktes C++-SLAM (OV²SLAM-Derivat mit OpenCV) nach WASM (~3,9 MB). `jsfeat` implementiert klassische Bildverarbeitung (inkl. Pyramiden-Lucas-Kanade `optical_flow_lk`) in reinem JavaScript (< 150 KB, MIT).

**Was wir lernen können:**
- **Verzahntes KLT-Zwischentracking im selben Worker (P1):** Solange genügend 3D-Inlier aus der letzten Ortung verfolgt werden können, braucht der Worker keinen teuren ORB+BFMatcher-Lauf, sondern verfolgt die Punkte per `cv.calcOpticalFlowPyrLK` und aktualisiert Position + Drehung per `cv.solvePnP(..., useExtrinsicGuess=true)` in wenigen Millisekunden. Erst unter einer Mindestquote (z. B. < 18 Punkte oder < 33 %) oder alle ~1,5–2,0 s folgt wieder ein globaler Abgleich gegen Drift. Das vermeidet einen zweiten Worker mit doppeltem OpenCV-WASM-Speicher auf iOS (P4/P5).
- **Wichtige Anpassung gegenüber `ArgusAR` (Gyro-Pre-Warp):** Ein kleines `9×9`-LK-Fenster mit 3 Ebenen verliert bei 10–15 Hz und 50°/s Schwenk (~53 px Versatz auf 480 px Bildbreite) sofort die Spur. Da wir 3D-Punkt $X_i$ und Gyro-Drehung $R_{\text{pred}}(t)$ kennen, projizieren wir $X_i$ mit $(R_{\text{pred}}(t), c_{t-1})$ vorab ins neue Bild und rufen `calcOpticalFlowPyrLK` mit **`cv.OPTFLOW_USE_INITIAL_FLOW`** auf (Fenster `15×15` bis `21×21`, Vorwärts-Rückwärts-Schwelle `1,0–1,5 px`).
- **Nur 1-Kanal-Graubild an den Worker senden:** Ein 480×854-Graubild (`Uint8Array`) hat ~410 KB statt ~3,6 MB (720×1280 RGBA in `web/index.html:491`) – rund 9× weniger Kopier- und Transferlast.

**Was nicht passt:** GPLv3 verbietet jede Codeübernahme aus `AlvaAR`/`ArgusAR`. Deren reines SLAM hat weder Weltmaßstab noch Karten-Wiederfinden.

### 3.3 `hiukim/mind-ar-js` (MIT) & `cvg/Hierarchical-Localization` (`hloc`, Apache-2.0, *neu*)
**Was sie technisch machen:** `mind-ar-js` trackt planare Bildziele im Browser-Worker (k-Medoids-Baum für Binärdeskriptoren, projektionsgeführtes Nachmatchen, One-Euro-Filter). `hloc` ist die wissenschaftliche Referenz-Pipeline für 6-DoF-Lokalisierung gegen COLMAP-Karten (Globale Bildauswahl → lokales Matching → Covisibility-Clustering → PnP-RANSAC).

**Was wir lernen können:**
- **Projektionsgeführter Zweitabgleich ohne globalen Ratio-Test (P3):** Viele gestörte Bilder in `karten_vergleich.py` liefern im ersten Durchlauf 10–24 richtige Inlier – zu wenig für die harte 25er-Schwelle, aber genug für eine grobe Pose. Projiziert man mit dieser Grobpose die lokalen Kartenpunkte (`subset`) per `projectPoints` ins Bild und sucht für ungematchte Bildmerkmale nur noch im Umkreis von **12–15 px** den besten Hamming-Partner (≤ 75–80), lassen sich grenzwertige Schnee-/Dämmerungsbilder oft über die Annahmeschwelle heben. *Schutzregel:* Räumliche Mindeststreuung im Bild prüfen, damit regelmäßige Fenster-/Ziegelmuster keine falsche Pose selbst bestätigen.
- **Covisibility-Clustering vor RANSAC (`hloc`, P2/P3):** Ohne Vorwissen streuen falsche Matches über den gesamten Platz (Inlier-Quote oft < 15 %). Gruppiert man die gefundenen Paare anhand ihrer Quellkameras (`SRC` in `web/index.html:181`, Nachbarschaft ≤ 6 m in `CAMS`) und führt PnP zuerst auf dem stärksten zusammenhängenden Kamera-Cluster aus, steigt die Inlier-Quote im Cluster drastisch.
- **One-Euro-Filter (P6):** Geschwindigkeitsabhängige Glättung für `S.posDraw` (ruhig halten im Stand, sofort mitlaufen beim Gehen) statt starrer Zeitkonstante.

**Was nicht passt:** Die neuronalen `hloc`-Backends (NetVLAD, SuperPoint + LightGlue) und das `tfjs`-Frontend von `mind-ar-js` sind für unseren statischen Browser-Stack zu groß.

### 3.4 Offizielles `opencv/opencv` JS-Buildsystem (Apache-2.0, *neu*) & `PoseLib`-Prinzipien (BSD-3, *neu*)
**Direkte Binärprüfung unserer lokalen `web/opencv.js` (`10.378.215 Bytes` = 9,90 MB):**
1. **2,42 MB reiner Base64-Ballast (+33,3 %):** Die Datei enthält `218,3 KB` JS-Glue und einen `9,68 MB` großen Base64-String für ein `7,26 MB` großes WASM-Binary (`SINGLE_FILE=1`). Allein ein Build mit separater `opencv.wasm` spart 2,42 MB unkomprimiert, ermöglicht `WebAssembly.instantiateStreaming` und verhindert die RAM-Spitze beim synchronen Base64-Dekodieren auf iOS Safari (P4, P5).
2. **Unnötige Module im aktuellen Build:** In unserer `web/opencv.js` ist u. a. `dnn_Net` (komplettes Deep-Learning-Modul), `AKAZE`, `KAZE`, `BRISK` und `calcOpticalFlowFarneback` einkompiliert. Da `opencv/opencv` selbst unter **Apache-2.0** steht und `platforms/js/build_js.py` samt `opencv_js.config.py` offiziell mitliefert, können wir ohne jedes GPL-Drittprojekt (`webarkit/opencv-em` wird nicht benötigt) per GitHub Action ein schlankes `opencv.js` + `opencv.wasm` bauen – inklusive explizitem JS-Export für `undistortPoints`.
3. **Bereits heute in unserer `web/opencv.js` vorhandene Schätze (sofort nutzbar ohne Neubau):**
   - `calcOpticalFlowPyrLK`, `OPTFLOW_USE_INITIAL_FLOW`, `projectPoints` (für P1).
   - **`SOLVEPNP_AP3P` und `SOLVEPNP_SQPNP` + `solvePnPRefineLM` (für P3):** Unser Worker nutzt bisher `SOLVEPNP_EPNP` (`web/index.html:164`). Bei 20 % Inlier-Anteil (Schnee/Störung) findet 400× RANSAC mit 4-Punkt-Stichproben rechnerisch nur in **47,3 %** der Fälle ein reines Inlier-Sample (bei 5 Punkten nur **12,0 %**). Mit dem 3-Punkt-Solver **`SOLVEPNP_AP3P`** steigt die theoretische Trefferwahrscheinlichkeit bei denselben 400 Iterationen auf **96,0 %** (bei 15 % Inliern von 18,3 % auf **74,1 %**).
   - **Interne Verzeichnungskorrektur:** `undistortPoints` steckt als C++-Funktion bereits im WASM und wird von `solvePnP`/`solvePnPRansac` automatisch aufgerufen, sobald `dist` in `web/index.html:162` mit `[k1, 0, 0, 0]` statt Nullen befüllt wird.

### 3.5 `Multi-Index Hashing (MIH)` (*neu*) & `rsasaki0109/visual-map-localizer` (Apache-2.0)
**Was sie für P2 (Kaltstart ohne Vorwissen) leisten:**
- Der Kaltstart prüft heute alle 69.057×256-Bit-Deskriptoren per Brute Force (2,5–3,8 s am Handy).
- **Zwei leichte Alternativen ohne Server:**
  1. **Multi-Index Hashing (Norouzi et al., Standardverfahren für 256-Bit-ORB):** Teilt jeden 32-Byte-ORB-Deskriptor in z. B. sechzehn 16-Bit-Blöcke (16 flache Lookup-Tabellen à 65.536 Einträge, reines `Uint32Array` in JS). Kandidaten mit kleinem Hamming-Abstand teilen nach Schubfachprinzip mindestens einen exakten 16-Bit-Block – ersetzt den linearen Scan über 69.057 Punkte ohne Qualitätsverlust.
  2. **Kamera-Voting über `SRC`/`CAMS`:** Grober Vorab-Scan (z. B. nur die 250 stärksten Query-ORB-Punkte oder ein k-Medoids-Baum wie in `mind-ar-js`) stimmt über die Top-8-Rundgang-Kameras in `SRC` ab; danach voller räumlicher Abgleich nur gegen deren ~8.000–12.000 Merkmale.
- Aus `visual-map-localizer` zusätzlich für **P8** übernehmen: Auswertung des **Rotationsfehlers in Grad** (Median / p90 / Max) in `karten_vergleich.py`, da Positionsfehler allein unruhige AR-Überlagerungen am Horizont nicht abbilden.

### 3.6 `verlab/accelerated_features` (`XFeat`, Apache-2.0, *neu*)
**Was es technisch macht:** Ultraleichtes neuronales Merkmalsnetz (CVPR 2024), speziell für CPU- und Embedded-Echtzeit entworfen (deutlich kleiner und schneller als SuperPoint/DISK).
- **Nutzen für P3 (mittelfristiger Forschungspfad):** Handgebaute Intensitätsvergleiche (ORB und auch TEBLID) brechen ein, wenn Schnee oder Schlagschatten lokale Helligkeitsgradienten umkehren. XFeat über `onnxruntime-web` (MIT, WASM/WebGL) wäre im Gegensatz zu SuperPoint im mobilen Browser prinzipiell lauffähig (ca. 3–4 MB Modellgröße, Laufzeit am Handy zu messen), erfordert aber einen Neubau der Kartendeskriptoren.

### 3.7 `AR-js-org/locar.js` (MIT) & WebXR (`immersive-web`)
- **`locar.js` (P7):** Richtige Trennung der Kompass-Quellen (`deviceorientationabsolute` auf Android vs. `webkitCompassHeading` mit Genauigkeitsprüfung auf iOS). Wichtig: Keine ungefilterte Spherical-Mercator-Projektion für Meter-Abstände übernehmen – in Berlin (`52,50° N`) verzerrt `1 / cos(52,50°)` horizontale Strecken um den Faktor **1,64**; stattdessen immer lokales Tangentialsystem (ENU) nutzen.
- **WebXR `immersive-ar` (Android-Sonderpfad):** Auf iOS Safari nicht verfügbar und daher kein Ersatz für unseren Stack. Auf Android Chrome könnte eine optionale `immersive-ar`-Session mit `dom-overlay` perspektivisch natives 60-Hz-VIO liefern, sobald die Verknüpfung mit einem einmaligen Kamera-VPS-Anker sauber gelöst ist (niedrige Priorität gegenüber KLT).

---

## 4. Empfehlungen (nummeriert nach Nutzen)

| Nr. | Empfehlung | Baustelle | Vorbild | Aufwand | Wie wir den Nutzen messen |
|---|---|---|---|---|---|
| **1** | **3-Punkt-RANSAC (`SOLVEPNP_AP3P`) + `solvePnPRefineLM` + projektionsgeführter Zweitabgleich (12–15 px Radius):** Bereits in unserer `web/opencv.js` exportiert; hebt grenzwertige Ortungen (10–24 Erst-Inlier) ohne Kartenneubau über die Schwelle. | P3 | OpenCV `calib3d` (Binärprüfung `web/opencv.js`), `mind-ar-js` (`matching.js`), `hloc` | klein | `karten_vergleich.py --modus raeumlich --vorwissen ohne sicht80` (Trefferquote **gestört** + Laufzeit ms) |
| **2** | **Gyro-geführtes Lucas-Kanade im bestehenden Worker:** Letzte 3D-Inlier mit $(R_{\text{pred}}(t), c_{t-1})$ vorprojizieren, per `calcOpticalFlowPyrLK` (`OPTFLOW_USE_INITIAL_FLOW`, `15×15`, 3 Ebenen, FB ≤ 1,2 px) auf 360–480 px Graubild verfolgen (10–15 Hz), `solvePnP` iterativ; globaler ORB-Abgleich nur alle ~1,5–2 s oder unter 33 % Spurquote + Latenzkompensation. | P1, P4 | `ORB-SLAM3` / `ArgusAR` (Idee) + eigene Gyro-Projektion | mittel | `gehtest.py` + `geh_auswertung.py` (Positionsrate Hz, Abstand zum Sollweg, Sprünge) + Feldtest beim Gehen |
| **3** | **iOS-Safari-Härtung & Frame-Sync:** Paralleles `Promise.allSettled` für `DeviceMotion` + `DeviceOrientation` ohne Vorab-`await`, `captureTime`-Fenster `[t - 500 ms, t + 50 ms]`, Render-Rotation auf `frameTime() - S.lag` koppeln. | P4, P6 | `quar_engine` (`sensors.ts`, `camera.ts`, `backdrop.ts`) | klein | Erster iPhone-Feldtest (CSV: `gyro`, `capT`, `lag`, `errBefore`) |
| **4** | **Aufnahme- & Replay-Werkzeug für echte Smartphone-Läufe + Drehfehler-Metrik:** Kleine `record.html` speichert zeitgestempelte Graubilder + Roh-Sensordaten für deterministisches Headless-Replay; `karten_vergleich.py` um Rotationsfehler (°) erweitern. | P8, P4, P6 | `quar_engine` (`record.html`, `replay.mjs`), `visual-map-localizer` | mittel | Deterministische Reproduzierbarkeit von Android-/iPhone-Läufen in Playwright; Median/p90 Drehfehler (°) |
| **5** | **Offizieller schlanker Apache-2.0-OpenCV-WASM-Build (separate `.wasm` statt Base64):** Per GitHub Action über `opencv/platforms/js/build_js.py` mit Funktions-Whitelist (ohne `dnn`/`objdetect`/`photo`, mit `undistortPoints`, `-s SINGLE_FILE=0`). | P5, P4 | `opencv/opencv` (`platforms/js/build_js.py`) | mittel | Downloadgröße (Ziel ~2,5–3,5 MB roh / ~1 MB gzip statt 9,9 MB), Startzeit & RAM auf iOS, alle 4 Pflicht-Tests grün |
| **6** | **Schneller Kaltstart ohne Vorwissen (< 0,5 s):** Kamera-Voting / Covisibility-Clustering über `SRC`/`CAMS` oder Multi-Index-Hashing (16-Bit-Teilschlüssel) in JS vor dem Vollabgleich. | P2 | `hloc` (Covisibility), Norouzi et al. (MIH), `mind-ar-js` | mittel | `karten_vergleich.py --vorwissen ohne`: ms/Bild und Trefferquote klar/gestört gegen Brute Force |
| **7** | **Weiches Gyroskop-Tor nur für schwache Ortungen & One-Euro-Positionsfilter:** Enges Gyro-Tor (< 4–5°) nur bei < 25 Inliern oder Sprüngen ≥ 1 m (kein Deadlock bei starken Ortungen!); One-Euro-Filter für `S.posDraw`. | P6, P3 | Gegenprüfung an `tests/protokolle/*.csv`, `mind-ar-js` (`one-euro-filter.js`) | klein | Re-Simulation auf allen 6 Feld-CSVs (0 verlorene Stark-Ortungen) + Gehtest-Ruhe im Stand |
| **8** | **Radiale Verzeichnung (`k1`) in PnP und Shader nutzen:** Gespeicherten/kalibrierten `k1`-Wert an den `dist`-Vektor von `solvePnP(Ransac)` (`web/index.html:162`) und den WebGL-Punkteshader übergeben. | P6 | Eigene Binärprüfung `web/opencv.js` + `docs/03_Pipeline.md` (`calib2.py`) | klein | Rückprojektionsfehler (`reproj` px) am Bildrand an den 122 Testbildern |
| **9** | **Kompass-Nordbindung + lokales ENU-GPS als grober Vorfilter:** `deviceorientationabsolute` (Android) / `webkitCompassHeading` (iOS) + ENU-Umrechnung mit `cos(lat₀)` zur groben Sektorwahl beim Kaltstart. | P7, P2 | `locar.js` (ohne deren Mercator-Fehler) | mittel | Erst nach Nord-Einmessung der Karte (`docs/05` E2) |
| **10** | **Forschungsversuch XFeat (`onnxruntime-web`) gegen Schnee/Jahreszeiten:** Offline in Python auf Schnee-/Tageswechsel-Bildern gegen semantisch maskiertes ORB testen, bevor Browser-Aufwand entsteht. | P3 | `verlab/accelerated_features` (`XFeat`) | groß | Offline-Vergleich auf Tag-2-/Schnee-Testbildern (Trefferquote & ms) |

---

## 5. Was nicht geprüft wurde

- Kein externes Repository wurde in dieser Sitzung live geklont, gebaut oder auf einem Endgerät ausgeführt.
- Die exakte Dateigröße des vorgeschlagenen Apache-2.0-Custom-Builds (`opencv.js` + separate `opencv.wasm` ohne `dnn`) ist noch nicht kompiliert; sicher gemessen ist bisher der reine Base64-Aufschlag von **2,42 MB** in unserer aktuellen `web/opencv.js`.
- Ob `SOLVEPNP_AP3P` bei einzelnen entarteten 3-Punkt-Konfigurationen im Feld häufiger Mehrdeutigkeiten erzeugt als `EPNP` (4+ Punkte), muss vor einer Übernahme mit `karten_vergleich.py` (inkl. `max m`-Ausreißerspalte!) gegen `main` gemessen werden.
- Laufzeit und Speicherbedarf von `onnxruntime-web` mit `XFeat` auf Mittelklasse-Smartphones und iOS Safari sind ungeprüft.

---

## Prüfvermerk (Claude, 17.12.2026)

Nicht von Gemini. Geprüft an Code und Daten, Einzelheiten in `Web-AR-Vergleich_Claude.md`, Abschnitt 6:

1. **Stimmt:** Größen von `web/opencv.js` (Base64-Aufschlag 2,42 MiB), die Liste der vorhandenen Funktionen (AP3P, SQPNP, `solvePnPRefineLM`, `calcOpticalFlowPyrLK`, `OPTFLOW_USE_INITIAL_FLOW`, `projectPoints`; in Node geladen), das ±5000-ms-Fenster, die Messung zum 3°-Tor, `Promise.allSettled` in PR #8.
2. **Zu korrigieren, 3.4 und Empfehlung 1:** OpenCV zieht im RANSAC für EPNP **5** Punkte, für AP3P **4** (`solvepnp.cpp:243-253`, OpenCV 4.10). Richtig ist bei 20 % Inliern 12,0 % → 47,3 % (nicht 47,3 % → 96,0 %), bei 15 % 3,0 % → 18,3 %.
3. **Zu korrigieren, 3.5:** Multi-Index Hashing findet mit 16 Blöcken à 16 bit per exaktem Blocktreffer nur Paare bis 15 bit sicher. Echte ORB-Paare liegen oft bei 30–60 bit. „Ohne Qualitätsverlust“ gilt nur mit Suchradius je Block.
4. **Zeile:** Der > 10°-Neuanschluss steht in `web/index.html:565`, nicht `:527`. `undistortPoints` ist in unserer OpenCV.js nicht als JS-Funktion exportiert.
5. **Empfehlung 8:** `k1` = −0,048 gibt es nur für das Aufnahme-Handy (`docs/02`); für andere Handys fehlt der Wert.

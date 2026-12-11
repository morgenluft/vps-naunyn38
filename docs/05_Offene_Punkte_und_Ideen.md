# 05 – Offene Punkte und Ideen zur Optimierung

Sortiert nach erwartetem Nutzen. Die Rahmenbedingung bleibt: **Alles läuft im mobilen Browser.** Kein Server-Code ist möglich; der Server liefert nur statische Dateien aus, PHP ist gesperrt.

## A. Robustheit (wichtigste Baustelle)

1. **Wetter und Jahreszeit:** Die Karte stammt von einem Tag ohne Schnee. Bei Schnee gibt es 70–80 % weniger Treffer.
   - Zusätzliche Rundgänge bei anderem Wetter und Licht aufnehmen und in dieselbe Karte einbauen (gleiche COLMAP-Rekonstruktion, neue Bilder registrieren, mehr Merkmale).
   - Merkmale nur von Fassaden, Gesimsen und Fenstern verwenden; Boden, Autos und Bäume rausfiltern. Das ginge über Höhe und Ebenenzugehörigkeit oder eine einfache semantische Maske.
2. **Kartenabdeckung:** Außerhalb des Rundgangs (Straße Richtung Fluchtpunkt) fehlen Merkmale. Weitere Wege aufnehmen.
3. **Wiederfinden ohne Vorwissen:** Der Abgleich gegen alle 69.057 Merkmale dauert 2,5–3,8 s. Möglichkeiten:
   - ein Vokabelbaum oder eine Bag-of-Words-Suche über die Rundgang-Bilder, dann nur deren Merkmale prüfen;
   - grob nach Kompass vorfiltern (dazu Norden im Kartenrahmen bestimmen).
4. **Schwache Ortungen (3.3):** Die Schwellen (12 Punkte, 2,5 px, 1,5 m, 6°) sind nur an künstlich gestörten Bildern getestet. Mit echten Schneedaten prüfen.

## B. Genauigkeit zwischen den Abgleichen

1. **Lag-Rest und Sensordrift:** Fehler vor der Korrektur beim Drehen 2–3,5°.
   - Gyroskop direkt nutzen (`devicemotion.rotationRate`) und selbst integrieren statt `deviceorientation`. Das ist weniger geglättet und hat weniger Verzögerung.
   - Alternativ die Generic Sensor API (`RelativeOrientationSensor`, nur Chrome).
2. **Bewegung zwischen den Abgleichen:** Die Position bleibt zwischen zwei Ortungen stehen.
   - Leichtes optisches Tracking zwischen den Ortungen: Lucas-Kanade (`calcOpticalFlowPyrLK`) auf den passenden Punkten der letzten Ortung, PnP pro Bild nur mit diesen Punkten. Das wäre ein Mini-SLAM und würde Position und Drehung mit Bildrate nachführen.
   - Schrittzählung bzw. Beschleunigung ist eher ungenau.
3. **Bildwinkel:** pro Gerät einmal kalibrieren und speichern (passiert schon). Für andere Handys prüfen, ob die Einschwingzeit von 5 Ortungen reicht.

## C. Rechenzeit

1. Den Abgleich vom Brute-Force-kNN (BFMatcher in WASM) umstellen auf:
   - Vorauswahl der Kartenmerkmale nach Sichtbarkeit: Zu jedem Merkmal merken, von welchen Rundgang-Positionen es sichtbar war, und nur Merkmale nahe der aktuellen Position nehmen.
   - LSH- oder Multi-Index-Hashing für ORB in JavaScript.
2. Bild auf 540 px statt 720 px verkleinern und vergleichen (Treffer gegen Zeit).
3. WebGPU-Matching (Hamming über Compute Shader). Würde auf neueren Handys deutlich beschleunigen.
4. Statt OpenCV.js (9 MB) nur einen eigenen kleinen ORB- und PnP-Kern in WASM (SIMD) bauen.

## D. Plattform

1. **iPhone/Safari ist noch ungetestet.** Zu prüfen sind `requestPermission`, WebGL2, `requestVideoFrameCallback`, das Laden von OpenCV.js im Worker und die Speichergrenzen.
2. HTML-Cache des Share-Servers: Die Versionsnummer könnte in den Dateinamen, oder die Seite lädt einen kleinen Loader mit Cache-Busting.
3. Protokoll: Die Seite kann nichts auf den Server schreiben. Lösung im Moment: `localStorage`, beim nächsten Start „Letztes Protokoll“ herunterladen.

## E. Inhalte und Produkt

1. 3D-Inhalte statt Testpunkten einblenden, z. B. die früheren 360°-Illustrationen (Gaussian Splats) oder Silhouetten. Ankerpunkte im lokalen Rahmen festlegen.
2. Norden bestimmen: Karte über zwei oder drei Gebäudeecken an Kartendaten oder Luftbilder anbinden. Damit würden Kompass-Vorfilterung und GPS-Grobortung möglich.
3. Arbeitsablauf für neue Orte: Drehvideo plus Rundgang-Video → Pipeline → Upload. Die Pipeline sollte dafür als ein Skript laufen.

## Bekannte Kleinigkeiten

- Zwei Werte in `frame.json` lassen sich nicht exakt nachrechnen: `ground` (2 cm) und der aus der Kamerahöhe geschätzte Maßstab (2,5 %); siehe `make_frame.py`. Die Datei im Paket bleibt maßgeblich.
- `pnptest2.py` und `markertest.py` erwarten den Arbeitsordner (`pipeline/arbeitsordner_anlegen.py`). `sfm2.py` und `map3.py` sind ungeprüft nachgerechnet (Laufzeit mehrere Stunden auf 2 Kernen).
- Die Grobsuche nach dem Bildwinkel (meiste passende Punkte) ist ungenau. Sie wird nur noch als Startwert genutzt, wenn nichts gespeichert ist.
- Die Ebenen Kanten und Panorama stimmen nur an der Markierung (keine Parallaxe).
- Die Entfernungen der Messpunkte sind von Hand gesetzte Werte (`pipeline/karte/pins.json`), keine Messung. Nur die Haustür lässt sich aus der Karte prüfen (20,4 m statt 19,5 m). Der Torbogen (7,1 m) ist vermutlich zu nah.

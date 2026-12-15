# 03 – Pipeline: vom Video zur Karte

Pakete: siehe `requirements.txt` (Versionen fest), dazu ffmpeg. Laufzeiten gelten für 2 CPU-Kerne ohne GPU.

## Arbeitsordner

Die Skripte in `pipeline/panorama/` und `pipeline/karte/` lesen und schreiben relativ zum **aktuellen Ordner**. Diesen legt man einmal an:

```bash
python pipeline/arbeitsordner_anlegen.py --work arbeit          # mit allen Zwischenergebnissen
python pipeline/arbeitsordner_anlegen.py --work neu --leer      # nur Eingaben, um die Pipeline von vorn zu rechnen
cd arbeit/karte && python ../../pipeline/karte/pnptest2.py      # Beispiel
```

Neu geschriebene Skripte (`make_pairs.py`, `make_frame.py`, `export_server.py`, alle Tests) nehmen Pfade als Argumente und laufen von überall.



## Schritt 1: Panorama aus dem Drehvideo (`pipeline/panorama/`)

1. Einzelbilder erzeugen:
   ```
   ffmpeg -i V_20261207_084953_ES5_1.mp4 -vf "fps=1,scale=720:-1" -q:v 2 g/%03d.jpg
   ```
   Das ergibt 74 Bilder (= `daten/bilder/drehvideo_1fps/`). Testbilder um 0,5 s versetzt: `-ss 0.5` (= `drehvideo_testbilder/`).
2. `calib2.py`:
   - SIFT-Merkmale finden und Paare abgleichen.
   - Eigene Ausgleichsrechnung nur für Drehungen, mit **gemeinsamer** Brennweite und k1.
   - Der pycolmap-Bündelausgleich hatte pro Bild eine eigene Brennweite geschätzt (117–1395 px) und war unbrauchbar.
   - Ergebnis: f = 1101,98 px, k1 = −0,048, mittlerer Fehler 1,8 px.
3. `render.py 4096`: Panorama mit Horizontausgleich rendern. Erfasst ist der Bereich von +57° bis −70°.
4. `localize.py orb|sift`: Ortung nur aus der Drehung testen. 73 von 73 Testbildern gefunden, Median 1,7°.
5. `export_ref_aus_browser.py --video V_20261207_084953_ES5_1.mp4 --out neu_referenz`:
   - Die **v2-Seite** (`web/index_v2_nur_drehung.html`, nicht die aktuelle) erzeugt im Browser ORB-Merkmale auf gerenderten Panorama-Ausschnitten, das Panorama und die Kanten (gerade Linien aus HoughLinesP, pro Bild).
   - Das Skript setzt `ref.json` in die Seite ein, wählt das Video aus und lädt das Ergebnis heraus: `ref_desc.bin`, `ref_rays.bin`, `ref_meta.json`, `pano.jpg`, `edges.png`.
   - Am 11.12. geprüft: Ergebnis bytegleich mit den Paketdaten, etwa 15 min headless.

## Schritt 2: 3D-Karte aus dem Rundgang (`pipeline/karte/`)

1. Einzelbilder:
   - Rundgang mit 2 fps und 720 px Breite → `w_0001.jpg` … (244 Bilder).
   - Dazu 37 Bilder aus dem Drehvideo als `r_*.jpg`, damit Panorama und Karte verbunden sind. Beides zusammen liegt in `daten/bilder/rundgang_2fps/`.
   - Die `r_k`-Bilder sind dieselben Pixel wie `drehvideo_1fps/k.jpg` (ungerade k).
   - Testbilder für `pnptest2.py`: `ffmpeg -ss 0.25 -i V_20261209_150220_ES5_1.mp4 -vf "fps=1,scale=720:-1" -q:v 2 q/q_%03d.jpg` (= `rundgang_testbilder_1fps/`, 122 Bilder, liegen zeitlich zwischen den Kartenbildern).
2. **`make_pairs.py`** erzeugt `pairs.txt` (14.351 Paare, inhaltlich identisch mit der verwendeten Liste):
   ```
   python pipeline/karte/make_pairs.py --images arbeit/karte/img2 --out arbeit/karte/pairs.txt
   ```
   Die Regeln:
   - alle Paare der Referenzbilder untereinander;
   - jedes Referenzbild gegen jedes ungerade Rundgang-Bild;
   - Rundgang-Bilder mit bis zu 10 Bildern Abstand;
   - dazu alle Paare zwischen ungeraden Rundgang-Bildern.
3. `sfm2.py` (SIFT mit 2500 Merkmalen, SIMPLE_RADIAL, eine Kamera für alle Bilder):
   - Abgleich nur für die Paare aus `pairs.txt`.
   - Mit den Standardeinstellungen zerfiel die Karte in mehrere Teile.
4. `map3.py`: Rekonstruktion mit gelockerten Einstellungen.
   - `abs_pose_min_num_inliers` = 15, `abs_pose_min_inlier_ratio` = 0,12, `abs_pose_max_error` = 16, `min_num_matches` = 10.
   - Ergebnis `sparse3/0`: 227 Rundgang- und 29 Referenzbilder, 35.700 Punkte, Fehler 0,495 px.
5. **`make_frame.py`** legt den Rahmen fest (Ergebnis `frame.json`):
   ```
   python pipeline/karte/make_frame.py --model arbeit/karte/sparse3/0 --out frame.json --cam-height 1.5 --scale-factor 0.887 --compare daten/karte/frame.json
   ```
   - `up`: Mittel der Kamera-Oben-Richtungen aller Bilder. Stimmt exakt mit dem Original überein.
   - `ref_center`: Mittel der Referenzkameras. Stimmt exakt.
   - `ground`: häufigste Punkthöhe unterhalb der Kameras im Umkreis von 10 m. Weicht 2 cm vom Original ab; die ursprüngliche Regel ist unbekannt.
   - `scale`: aus der Kamerahöhe beim Gehen (Median = 1,5 m), mal Korrekturfaktor. Ergibt 2,5 % mehr als das Original, weil Boden und Statistik leicht abweichen. Mit `--scale` lässt sich der Wert direkt setzen.
   - **Die `frame.json` im Paket bleibt maßgeblich.** Alle Daten im Paket beruhen darauf.
6. `builddb2.py`:
   - ORB (1500, Skalenfaktor 1,2, 8 Ebenen) auf jedem Rundgang-Bild finden.
   - Abgleich mit den Nachbarn ±2, ±4 und ±6, nur bei mindestens 0,4 m Abstand zwischen den Bildern.
   - Triangulieren mit den bekannten COLMAP-Posen, dann nach Winkel, Fehler und Tiefe filtern.
   - Ergebnis: 51.105 Merkmale (`db2_*`).
7. `builddb3.py`: `A_pano2local` (Streuung etwa 1°) und `marker_local` berechnen.
8. `builddb5.py`: Die Panorama-Merkmale (`ref_desc` und `ref_rays`) bekommen eine Tiefe.
   - Aus Kartenpunkten innerhalb von 0,8° in derselben Richtung (Median der vordersten Gruppe), oder
   - aus dem Schnitt mit der Bodenebene (wenn er näher als 25 m liegt und näher als die Kartenpunkte).
   - Ergebnis: `db5` mit 69.057 Merkmalen.
9. **`export_server.py`** schreibt die Serverdateien:
   ```
   python pipeline/karte/export_server.py --karte daten/karte --ref daten/referenz_panorama/ref.json --pins pipeline/karte/pins.json --out out_vps-daten --copy daten/server_vps-daten/pano.jpg daten/server_vps-daten/edges.png
   ```
   Abgleich mit den Serverdateien im Paket:
   - `map_desc` ist bytegleich, `map_xyz` hat keine Abweichung.
   - **`map_pts`:** Die Filterregel ist rekonstruiert und ergibt exakt die 33.285 Punkte: Fehler < 2 px, Spur ≥ 3, Höhe −1 bis 30 m, |x| und |z| < 90 m (alte Skala; in der aktuellen ×0,887). Die Koordinaten weichen durch Rundung um höchstens 1 cm ab.
   - **Messpunkte:** Die Entfernungen wurden ursprünglich von Hand gesetzt (runde Werte), nicht aus der Karte gemessen. Sie stehen in `pins.json`. Position = Markierung + Entfernung × Richtung (lon/lat aus `ref.json`, mit A gedreht). Abweichung zu den Serverdaten unter 4 mm. Mit `--pin-depth` wird die Tiefe stattdessen aus Kartenpunkten geschätzt, sofern genug davon auf dem Strahl liegen (heute nur bei der Haustür: 20,4 m statt 19,5 m).
   - Rundgang: jedes 2. Kamerazentrum, Abweichung unter 1 mm.

**Wichtig:** Die `.npy`-Dateien und `frame.json` im Paket sind schon auf den korrigierten Maßstab umgerechnet. Mit der Pipeline neu erzeugt passen sie zusammen.

## Schritt 3: Tests

Python-Tests (im Arbeitsordner `arbeit/karte`):
- `python ../../pipeline/karte/pnptest2.py`
  - Ortung der 122 zurückgehaltenen Rundgang-Testbilder gegen `db2`.
  - Stand 11.12.: 82 von 122 geortet, Median 0,16 m, 90 % unter 0,24 m, etwa 390 ms pro Bild.
- `python ../../pipeline/karte/markertest.py db5_desc.npy db5_xyz.npy`
  - Ortung der 73 Drehvideo-Testbilder.
  - Stand 11.12.: 65 von 73, Position (0; 1,54; 0,01), Median 0,09 m.
- `python pipeline/tests/test_bildwinkel_schaetzung.py --karte daten/karte --bilder daten/bilder/rundgang_2fps`
  - Prüft die Schätzung der Brennweite über den kleinsten Rückprojektionsfehler.
- `python pipeline/tests/karten_vergleich.py --arbeit arbeit/karte --karte bisher=daten/server_vps-daten --karte neu=<ordner>`
  - Vergleicht Karten auf den Rundgang- und Markierungs-Testbildern, klar und gestört, mit klassischem oder räumlichem Ratio-Test. Ausgabe als Markdown-Tabelle für den Pull Request.

Browser-Tests (von überall; legen einen temporären Server mit `web/` und `daten/server_vps-daten/` an):
```
python pipeline/tests/make_testvideos.py --out testvideos            # still.y4m, walk.y4m, stoerung.y4m
python pipeline/tests/test_headless.py --cam testvideos/still.y4m --name markierung --sekunden 25
python pipeline/tests/test_schwache_ortung.py --cam testvideos/stoerung.y4m
python pipeline/tests/test_protokoll_speichern.py --cam testvideos/still.y4m
```
- Browser: Playwright-Chromium (`python -m playwright install chromium`), oder ein eigenes Chrome über `--chrome PFAD` bzw. die Umgebungsvariable `CHROME`.
- Erwartung, Stand 11.12.:
  - `still` an der Markierung: (0; 1,56; 0), 237 Punkte, 1,4 px.
  - `walk`: (2,1; 1,28; 7,0).
  - Bei `stoerung` werden einige Ortungen als „schwach“ übernommen.
  - Der Protokolltest findet den Knopf „Letztes Protokoll“.

# Mini-VPS im Browser – Übergabepaket (Stand 11.12.2026, Version 3.3)

Dieses Paket enthält alles, um das Projekt weiterzuentwickeln: Dokumentation, Web-Code, Python-Pipeline, Kartendaten, Referenzbilder und Feldtest-Protokolle.

## Worum es geht

Ein **visuelles Positionierungssystem (VPS) nur im Browser**, für WebAR auf Android und iPhone, ohne App und ohne ARCore/ARKit. Das Handy bestimmt aus dem Kamerabild seine **Position (Meter) und Blickrichtung** gegenüber einer vorher aufgenommenen 3D-Karte eines Ortes. Darauf werden Inhalte lagerichtig eingeblendet.

- **Testort:** Platz vor der Naunynstraße 38, Berlin-Kreuzberg. Eine Markierung auf dem Boden ist der Ursprung der Karte.
- **Live-Testseite:** https://share.morgenluft.jetzt/vps/ (Daten unter `/vps-daten/`). Mit `?v=33` öffnen, sonst lädt das Handy evtl. eine alte Version aus dem Zwischenspeicher.
- **Technik:** OpenCV.js 4.10 (WebAssembly) im Web Worker, ORB-Merkmale, Abgleich gegen 69.057 Kartenmerkmale mit 3D-Lage, PnP-RANSAC, Fusion mit dem Lagesensor (`deviceorientation`), WebGL2-Überlagerung.
- **Auftraggeber:** morgenluft.jetzt (Berlin), digitale Medien für Museen und Ausstellungen. Ziel: WebAR-Inhalte an festen Orten im Freien.

## Stand in einem Satz

An der Markierung stimmt die Position auf etwa 0,1 m und die Blickrichtung auf 1–2°. Schwächen: Schnee bzw. andere Wetterlagen, 0,5–3 s Rechenzeit pro Abgleich, Gebiete außerhalb des Rundgangs, noch nie auf dem iPhone getestet.

## Ordner

| Ordner | Inhalt |
|---|---|
| `docs/01_Architektur.md` | Aufbau der Web-Seite: Ablauf, Worker, Sensorfusion, Plausibilitätsprüfung, Überlagerung |
| `docs/02_Koordinaten_und_Formate.md` | Alle Koordinatensysteme, Matrizen, Dateiformate (Binärformate genau beschrieben) |
| `docs/03_Pipeline.md` | Wie Panorama, 3D-Karte und Merkmalsdatenbank entstanden sind, mit Befehlen |
| `docs/04_Testergebnisse.md` | Alle Labor- und Feldtests mit Zahlen und gefundenen Fehlern |
| `docs/05_Offene_Punkte_und_Ideen.md` | Bekannte Probleme, priorisierte Optimierungsideen |
| `web/index.html` | **Aktuelle Seite (Version 3.3)**, eine Datei, ca. 46 KB |
| `web/index_v2_nur_drehung.html` | Vorgänger (nur Blickrichtung gegen Panorama, kein PnP) zum Vergleich |
| `web/opencv.js` | Lokale Kopie OpenCV.js 4.10 für Tests ohne Internet (`?cv=/opencv.js`) |
| `requirements.txt` | Python-Pakete mit festen Versionen |
| `pipeline/arbeitsordner_anlegen.py` | Legt den Arbeitsordner an, den die Pipeline-Skripte erwarten |
| `pipeline/panorama/` | Kalibrierung des Drehvideos, Panorama-Erzeugung, Rotations-Ortung, Browser-Export der Referenzdaten |
| `pipeline/karte/` | Paarliste (`make_pairs.py`), Structure-from-Motion (pycolmap), Kartenrahmen (`make_frame.py`), Merkmalsdatenbank, Server-Export (`export_server.py`, `pins.json`), PnP-Tests |
| `pipeline/tests/` | Browser-Tests der Web-Seite (Playwright, simulierte Kamera), Testvideo-Erzeugung, Bildwinkel-Test |
| `daten/server_vps-daten/` | Genau die Dateien, die die Seite vom Server lädt (Maßstab korrigiert) |
| `daten/referenz_panorama/` | 360°-Panorama, Kameradaten des Drehvideos, Messpunkte (Pins), v2-Referenzdaten |
| `daten/karte/` | COLMAP-Modell, Kartenrahmen, Merkmalsdatenbanken als NumPy |
| `daten/bilder/` | Einzelbilder: Rundgang 2 fps (244 + 37 Referenz), Rundgang-Testbilder (122, zurückgehalten), Drehvideo 1 fps, Drehvideo-Testbilder |
| `tests/protokolle/` | CSV-Protokolle der Feldtests |
| `tests/bildschirmaufnahmen/` | Bildreihen aus den Bildschirmaufnahmen der Feldtests (Videos selbst nicht enthalten, zu groß) |

## Schnellstart (lokal testen)

```bash
cd web
mkdir -p vps-daten && cp ../daten/server_vps-daten/* vps-daten/
python3 -m http.server 8000
# Browser: http://localhost:8000/index.html?cv=/opencv.js&data=/vps-daten/&debug=1
```

`debug=1` stellt den Zustand als `window.__S` bereit. Automatisch (Playwright): siehe `docs/03_Pipeline.md`, Abschnitt Tests, z. B.
```bash
pip install -r requirements.txt && python -m playwright install chromium
python pipeline/tests/make_testvideos.py --out testvideos
python pipeline/tests/test_headless.py --cam testvideos/still.y4m --name markierung
```

Für Kamera und Lagesensor auf dem Handy braucht die Seite HTTPS.

## URL-Parameter der Seite

| Parameter | Wirkung |
|---|---|
| `cv=URL` | OpenCV.js von dieser Adresse laden (Standard: jsDelivr, dann docs.opencv.org) |
| `data=URL` | Ordner der Kartendaten (Standard `/vps-daten/`) |
| `fn=1.22` | Bildwinkel als Brennweite/Bildbreite vorgeben (Test der Selbstkalibrierung) |
| `debug=1` | `window.__S` = interner Zustand |

## Originalvideos (nicht im Paket, beim Auftraggeber)

- `V_20261207_084953_ES5_1.mp4`: Drehvideo an der Markierung, 1920×1080 hochkant, 60 fps, 74 s, vier Runden (waagerecht, oben, unten, waagerecht). Daraus Panorama und Referenzbilder `r_*`.
- `V_20261209_150220_ES5_1.mp4`: Rundgang über den Platz (ca. 2 min). Daraus `rundgang_2fps/w_*`.
- Bildschirmaufnahmen der Feldtests (je 1–2 min).

Kamera der Aufnahmen: 1×-Hauptkamera, f ≈ 1102 px bei 720 px Bildbreite. Das Testhandy (Android, Chrome) liefert im Browser ein Bild mit ca. 44,6° horizontalem Bildwinkel (f/Breite ≈ 1,219).

# Update zum Übergabepaket (11.12.2026, 11:50)

Enthält nur neue und geänderte Dateien, in derselben Ordnerstruktur. Über das bestehende Paket `VPS_Uebergabe_KI/` entpacken; vorhandene Dateien werden ersetzt, nichts wird gelöscht.

## Neu
| Datei | Zweck |
|---|---|
| `requirements.txt` | Python-Pakete mit festen Versionen (numpy, scipy, opencv-contrib-python, pycolmap 4.2.1, playwright) |
| `pipeline/arbeitsordner_anlegen.py` | Baut den Arbeitsordner, den die älteren Pipeline-Skripte erwarten (`arbeit/panorama`, `arbeit/karte`) |
| `pipeline/karte/make_pairs.py` | Erzeugt `pairs.txt`; Ergebnis inhaltlich identisch mit der verwendeten Liste (14.351 Paare) |
| `pipeline/karte/make_frame.py` | Bestimmt `frame.json` (up und ref_center exakt, Boden 2 cm, Maßstab aus Kamerahöhe 2,5 % Abweichung) |
| `pipeline/karte/export_server.py` | Schreibt `map_desc/xyz/pts/meta`; geprüft gegen die Serverdaten (bytegleich bzw. ≤ 1 cm Rundung) |
| `pipeline/karte/pins.json` | Von Hand gesetzte Entfernungen der 8 Messpunkte |
| `pipeline/tests/_browser.py` | Gemeinsame Hilfen: lokaler Server, Chrome/Chromium mit simulierter Kamera |
| `pipeline/tests/make_testvideos.py` | Erzeugt `still.y4m`, `walk.y4m`, `stoerung.y4m` aus Paketbildern |
| `daten/bilder/rundgang_testbilder_1fps/` | 122 zurückgehaltene Rundgang-Testbilder (`q_NNN.jpg`), gebraucht von `pnptest2.py` |

## Geändert
| Datei | Änderung |
|---|---|
| `pipeline/panorama/export_ref_aus_browser.py` | Nutzt die v2-Seite (dort steckt die Erzeugung), setzt `ref.json` ein, Pfade als Argumente. Geprüft: Ergebnis bytegleich. |
| `pipeline/tests/test_headless.py`, `test_schwache_ortung.py`, `test_protokoll_speichern.py`, `test_bildwinkel_schaetzung.py` | Keine festen Pfade mehr; Argumente statt Sandbox-Pfaden; Chrome über `--chrome`/`CHROME`, sonst Playwright-Chromium |
| `pipeline/karte/builddb3.py`, `builddb5.py`, `markertest.py` | Pfade auf den Arbeitsordner umgestellt (`g/`, `qd/`, `ref.json` … im aktuellen Ordner) |
| `README.md` | Ordnertabelle und Schnellstart ergänzt |
| `docs/03_Pipeline.md` | Arbeitsordner, alle neuen Skripte mit Befehlen und Prüfergebnissen, Tests neu |
| `docs/05_Offene_Punkte_und_Ideen.md` | „Kleinigkeiten“ aktualisiert (map_pts-Regel bekannt, Messpunkte von Hand gesetzt) |

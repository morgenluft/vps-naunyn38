# Übergabe an eine neue Sitzung (Claude Code, Stand 16.12.2026)

Dieses Dokument fasst zusammen, was eine neue Sitzung braucht, um nahtlos weiterzuarbeiten. Die Regeln und der aktuelle Status stehen in `CLAUDE.md`; dieses Dokument ergänzt die Einrichtung, die Messwerkzeuge und die Vorgeschichte.

## 1. Worum es geht
- Mini-VPS im Browser: Position (m) und Blickrichtung eines Handys am Platz Naunynstraße 38 (Berlin-Kreuzberg), ohne App, für WebAR auf Android und iPhone.
- Seite: `web/index.html` (eine Datei, OpenCV.js im Worker), Kartendaten: `daten/server_vps-daten/`.
- Live: https://share.morgenluft.jetzt/vps/ (Stand `main`), PR-Vorschauen unter `/vps/pr-N/` (Link postet der Bot in jedem PR).
- Server nur über den GitHub-Ablauf `.github/workflows/vps-tests.yml` beschreiben, nie per Share-Connector `publish_page` auf `vps` (löscht `opencv.js` und alle Vorschauen).

## 2. Stand der Versionen
| Version | PR | Status | Kern |
|---|---|---|---|
| 3.4 | #2 | übernommen | räumlicher Ratio-Test, `posHeld`/`capT`, iOS-Grundlagen |
| – | #3 | geschlossen | mehr Kartenmerkmale: zu viele Trefferverluste bei gestörten Bildern |
| – | #4 | offen, nachrangig | Kartenvariante B (66.579 Merkmale); Vorschau läuft noch mit altem Code |
| – | #5 | übernommen | Zusammenarbeitsregeln, `karten_vergleich.py` |
| 3.5 | #6 | übernommen | App-Rückkehr, Sprung-Schutz, weiche Höhe, Protokolle je Pfad |
| 3.6 | #7 | übernommen (`main`) | Sichtbarkeits-Filter (`map_src.bin`, `meta.cams`) |
| 3.7 | #8 | offen, Zweitprüfung beantwortet (`d300eba`) | Takt-Fehler, weiches Nachführen, direktes Gyroskop, Lag-Speicher |

Die PR-Texte enthalten alle Messwerte; die Zweitprüfungen und Antworten stehen als Kommentare darin.

## 3. Einrichtung in einer neuen Umgebung
```bash
pip install -r requirements.txt            # OpenCV, pycolmap, numpy, playwright …
python -m playwright install chromium
# Rohdaten (Bilder, COLMAP-Modell, db2/db5) aus dem Release holen und nach daten/ entpacken
gh release download v3.3-basis -p 'vps-rohdaten-naunyn38-v3.3.zip'
unzip -q vps-rohdaten-naunyn38-v3.3.zip -d daten      # Zip hat Windows-Pfade; unzip wandelt sie um (Warnung ist normal)
python pipeline/arbeitsordner_anlegen.py --work arbeit   # erzeugt arbeit/karte (q/, qd/, sparse3/0, frame.json, db2_* …)
python pipeline/tests/make_testvideos.py --out testvideos
```
`opencv.js` liegt in `web/`; der Test-Server der Skripte stellt es bereit.

## 4. Tests und Messungen
| Zweck | Befehl | Hinweis |
|---|---|---|
| Pflicht 1–4 (bei jeder Änderung an `web/index.html`) | siehe `CLAUDE.md` | |
| Karte / Abgleich offline | `python pipeline/tests/karten_vergleich.py --arbeit arbeit/karte --karte bisher=daten/server_vps-daten --karte neu=<ordner> --modus raeumlich` | `--vorwissen ohne kegel80 sicht80`, `--breite 720 540` |
| Gehtest 150 s im Browser | `python pipeline/tests/gehtest.py --name <name> --sekunden 150 [--web <anderer web-ordner>] [--extra "&gyro=0"]` | erzeugt `testvideos/gehtest_q.y4m` (122 Testbilder, je 1 s) beim ersten Lauf |
| Gehtest auswerten | `python pipeline/tests/geh_auswertung.py testergebnisse/geh_*.json --arbeit arbeit/karte` | Abgleiche, Genauigkeit zum Sollweg, Anzeige-Schritte |
| Gyroskop-Simulation (ab 3.7) | `python pipeline/tests/gyro_simulation.py [web-ordner]` | nachgestellte Sensordaten, inkl. schneller Schwenk und falscher Einheit |

Regeln für Messungen:
- Immer `main` und den eigenen Stand **nacheinander auf derselben Maschine** messen. Die Rechenzeiten schwanken zwischen Maschinen stark, zum Beispiel 0,5 s oder 1,1 s pro Abgleich für denselben Code.
- Einzelläufe des Gehtests streuen. Mindestens zwei Läufe je Stand.
- Für einen Vergleichsstand: `git worktree add ../main origin/main`, dann `--web ../main/web`.

## 5. Feldtest-Protokolle
In `tests/protokolle/` (CSV vom Handy, Semikolon, Dezimalkomma):
- `2026-12-07_test1_v1.csv`, `2026-12-09_test2_v2.csv`, `2026-12-11_test5_v32_schnee.csv`
- `2026-12-15_test6_v34_markierung.csv`: v3.4, an der Markierung; 22 von 24 Fixes angenommen, im Median 0,14 m von der Markierung.
- `2026-12-15_test7_v34_gehen.csv`: v3.4, bis 7,5 m gegangen, verfolgt, 0,25–0,33 s pro Fix.
- `2026-12-15_test8_pr4_karteB.csv`: Vorschau von PR #4 (Code 3.3 + Karte B), Spur nach dem Gehen verloren.

Mit v3.5–v3.7 gibt es noch **keinen** Feldtest. Neue CSV-Spalten werden immer hinten angehängt; Stand v3.7:
`…;version;cvUrl;hamMed;dtPos;yHeld;subsetArt;gyro;fps`

Die Bildschirmaufnahmen der Feldtests (MP4) liegen nicht im Repo. Wenn eine Aufnahme gebraucht wird, lädt der Mensch sie direkt in die Sitzung hoch.

## 6. Bekannte Eigenheiten
- Gehtest-Video springt einmal pro Sekunde um rund 1 m. Bei schnellem Takt (v3.7) wirkt das wie > 2,2 m/s und wird kurz festgehalten, das ist ein Testartefakt.
- `karten_vergleich.py` mit Vorwissen: Ein Markierungsbild wird mit jeder Vorwissen-Variante 8,7 m falsch geortet (ohne Vorwissen nicht). Das ist noch nicht untersucht.
- Weiche Höhenführung (seit 3.5): Unterschiede knapp unter 0,35 m werden nur langsam nachgeführt.
- Die Gyroskop-Prüfung ist nur nachgestellt; echte Sensordaten (Android, iOS) fehlen.
- Sicherheit:
  - Der FTP-Deploy läuft mit `ssl:verify-certificate no`.
  - Der Schlüssel in der Share-Konfiguration (`SHARE_API/_mcp/config.php`, nicht im Repo) sollte erneuert werden.

## 7. Zusammenarbeit
Mehrere Modelle arbeiten nacheinander; Abstimmung nur über GitHub (PR-Texte, Kommentare, Issues). Format der Prüfungen und Antworten: siehe `CLAUDE.md`. Übernommen wird nur durch den Menschen (Konto `morgenluft`) oder auf seine ausdrückliche Anweisung.

# 00 – Stand der Arbeiten

Diese Seite zeigt auf einen Blick, woran gerade gearbeitet wird, was auf eine Entscheidung wartet und was als Nächstes kommt. Wer an einem Thema arbeitet, trägt den Stand hier nach.
Zuletzt aktualisiert: **17.12.2026, nachmittags**, Claude (Opus 5.5). `main` steht auf `bace0c0`.

---

## 1. Deine nächsten Schritte (Mensch)

Abhaken von oben nach unten. Was KI-Modelle übernehmen, steht am Ende dieses Abschnitts.

**Erledigt seit gestern:** PR #9, #10 und #11 übernommen, Issue #1 geschlossen.

### A. Am Rechner, ca. 5 Minuten
Auf GitHub unter **Pull requests**: PR öffnen → **Merge pull request** → **Confirm merge**.

- [ ] **1. PR #13 übernehmen** (Recherche Web-AR, nur Dokumente). Danach **Issue #12 schließen**: Die Folgeaufgaben stehen in #14–#22.
- [ ] **2. PR #8 und PR #23 noch nicht übernehmen.** Erst nach dem Feldtest (B). Die beiden ändern dieselben Stellen in `web/index.html`; wer als Zweiter kommt, wird von einem Modell angepasst.

### B. Draußen: ein Feldtest für zwei PRs, ca. 30 Minuten
Vorher: Akku voll, Energiesparmodus **aus**. Immer derselbe Weg, möglichst nahe an der Markierung beginnen. Nach **jedem** Lauf das Protokoll speichern.

- [ ] **3. Lauf 1 – v3.7 (PR #8), Standard:**
  `https://share.morgenluft.jetzt/vps/pr-8/?cv=/vps/opencv.js&data=/vps/pr-8/vps-daten/&v=d300eba`
- [ ] **4. Lauf 2 – v3.7 ohne Gyroskop:** derselbe Link mit `&gyro=0` am Ende.
- [ ] **5. Lauf 3 – Panorama-Rückfall (PR #23):**
  `https://share.morgenluft.jetzt/vps/pr-23/?cv=/vps/opencv.js&data=/vps/pr-23/vps-daten/&v=3bcb691`
  (Nur wenn der Testlink-Kommentar im PR schon `3bcb691` nennt; die Prüfung lief beim Schreiben noch.)
- [ ] **6. Worauf achten:** Bleibt das Bild beim Drehen ruhig (Lauf 1 gegen 2)? Stimmt die Höhe nahe der Markierung, also kein Sprung um etwa einen halben Meter nach oben (Lauf 3)? Geht die Spur beim Gehen verloren?
- [ ] **7. Die drei CSV-Dateien einem Modell geben.** Es wertet `gyro`, `lag`, `errBefore` (#8) und `pnpSet` (#23) aus.

### C. Entscheiden (nach dem Feldtest)
- [ ] **8. PR #8 und PR #23:** Was im Feld gut läuft, übernehmen; zuerst den, der überzeugender ist. Der andere wird danach angepasst.
- [ ] **9. PR #4 (Karte Variante B):** schließen *oder* ein Modell beauftragen, sie mit dem aktuellen Code neu zu messen.

### Das erledigen KI-Modelle (nur anstoßen)
- **Semantische Karte** (3.1): mit dem Abgleich aus #23 neu messen und die Gegenproben machen.
- **Zusammenführen von #8 und #23** nach deiner Entscheidung.
- **`CLAUDE.md` auf diese Seite verweisen lassen**, sobald #8 übernommen ist.
- **Ein Issue aus #14–#22 beginnen** (Abschnitt 4), wenn du eines freigibst.

---

## 2. Überblick

Status: **wartet auf Mensch** (fertig, Übernahme oder Entscheidung offen) · **in Arbeit** · **geplant** · **erledigt**.

| Thema | Wo | Status | Nächster Schritt | Wer |
|---|---|---|---|---|
| v3.7: Takt-Fehler, weiches Nachführen, direktes Gyroskop | PR #8, `feat/v3.7-tracking-und-takt` | **wartet auf Mensch** | Feldtest (Standard gegen `&gyro=0`), dann übernehmen | Mensch |
| Abgleich: Panorama nur, wenn es zur Rundgang-Pose passt (Höhenversatz +0,5 m) | PR #23, `fix/pnp-panorama-rueckfall` | **wartet auf Mensch**; Prüfung Gemini: übernehmen, Punkte 1/2/4 umgesetzt (`3bcb691`) | Feldtest, dann übernehmen; danach mit #8 zusammenführen | Mensch, dann Claude |
| Recherche: vergleichbare Web-AR-Projekte | Issue #12, PR #13, `docs/recherche/` | **wartet auf Mensch**; Claude und Gemini fertig, gegenseitig geprüft | PR #13 übernehmen, #12 schließen | Mensch |
| Karte Variante B (Ausreißer weg, keine Deduplizierung) | PR #4, `feat/karte-variante-b` | **wartet auf Entscheidung** | mit aktuellem Code neu messen oder schließen | Mensch |
| Semantische Karte (Autos, Bäume, Boden ausblenden) | `feat/semantische-karte`, **nur lokal, nicht committet** | **in Arbeit**, ruht bis #23 entschieden ist | mit `--panorama vergleich` neu messen (siehe 3.1) | Claude |
| Folgeaufgaben aus der Recherche | Issues #14–#22 | **geplant** | siehe Abschnitt 4 | – |
| Übergabe-Dokument, CI-Vorschau, Statusseite | PR #9, #10, #11 | **erledigt** (17.12.) | – | – |
| v3.4-Paket | Issue #1 | **erledigt** (geschlossen 17.12.) | – | – |
| Bereinigte Karte (24.583 Merkmale) | PR #3 | abgelehnt | lokalen Branch `feat/kartenqualitaet` bei Gelegenheit löschen | – |

Übernommen auf `main`: v3.4 (#2), Zusammenarbeit (#5), v3.5 (#6), v3.6 (#7), Übergabe (#9), CI-Vorschau (#10), Statusseite (#11).

---

## 3. Laufende Arbeiten im Detail

### 3.1 Semantische Karte (`feat/semantische-karte`, nur lokal)

**Ziel:** Merkmale nur von festen Bauteilen (Fassade, Mauer, Zaun, Mast, Schild). Kommt aus `docs/05`, Punkt A1.

**Gebaut (lokal):**
- `pipeline/karte/mask_semantik.py`: Masken je Bild mit SegFormer-B0 (Cityscapes).
- `pipeline/tests/merkmal_klassen.py`: zeigt, auf welcher Bildklasse die Kartenmerkmale liegen.
- Neue Optionen, ohne Angabe wie bisher:
  - `sfm2.py --masks`
  - `builddb2.py --masks --spatial-neighbors`
  - `builddb5.py --no-ground --ymin`
  - `export_sichtbarkeit.py --src`
- `export_server.py` liest und schreibt JSON jetzt als UTF-8.

**Gemessen am 16.12.** (`karten_vergleich.py --modus raeumlich`, ohne Vorwissen, Abgleich wie auf `main`):

| Karte | Merkmale | Rundgang klar | Rundgang gestört | Markierung klar | Markierung gestört | p90 Rundgang |
|---|---|---|---|---|---|---|
| bisher | 69.057 | 85/122 | 20/122 | 64/73 | 14/73 | 0,25 m |
| Kontrolle (neuer Code, ohne Optionen) | 69.104 | 86 | 20 | 62 | 14 | 0,25 m |
| maskiert | 70.434 | **69** | **0** | 63 | 16 | **0,62 m** |
| maskiert, ohne Boden-Panorama | 60.131 | 72 | 2 | **44** | 13 | 0,61 m |
| maskiert, räumliche Nachbarn | 79.485 | 74 | 1 | 61 | 16 | 0,63 m |

- 36 % der bisherigen Rundgang-Merkmale liegen auf geparkten Fahrzeugen.
- **Neu (PR #23):** Ein Teil des schlechten Ergebnisses ist ein Fehler im Abgleich, nicht in der Maske.
  - Ohne Auto-Merkmale zieht das leicht verkippt eingepasste Panorama (etwa 0,8°) die Pose um etwa 0,5 m nach oben.
  - #23 behebt das im Abgleich, gemessen an der Markierung: y 2,07 → 1,57 m.
- **Vermutung (nicht gemessen):** Die Testbilder stammen vom selben Tag wie die Karte, mit denselben Autos. Der Test bevorzugt deshalb Auto-Merkmale.

**Nächste Schritte:**
1. Änderungen committen (bisher nur lokal).
2. Alle Varianten mit `karten_vergleich.py --panorama vergleich` (aus #23) neu messen. Erst danach zeigt sich, was die Maske selbst kostet.
3. Fehlende Messungen nachholen:
   - Variante `--ymin 1.2` messen;
   - räumliche Nachbarn mit `sicht80`;
   - Pflicht-Tests `pnptest2.py` / `markertest.py`.
4. Gegenproben:
   - nur Fahrzeuge und Personen maskieren;
   - Erosion 0 oder 3 px statt 9.
5. **Testbilder von einem anderen Tag** (andere Autos) aufnehmen. Nur damit lässt sich die Vermutung prüfen.
6. Kleinigkeiten:
   - Tabellen als UTF-8 schreiben;
   - in `export_sichtbarkeit.py` `encoding` beim Lesen von `frame.json` ergänzen;
   - klären, warum db2 21 Merkmale weniger hat (51.084 statt 51.105).
7. Eigentliche Ursache von #23 (Neigung des Panoramas in `A_pano2local`) in der Karte beheben. Gehört in einen eigenen Karten-PR.

### 3.2 v3.7 (PR #8)
- **Fertig und geprüft:** Takt-Fehler behoben, adaptiver Takt (400 / 900 / 500 ms), weich nachgeführte Anzeige, direktes Gyroskop mit Rückfall, gemerkter Lag.
- Das Gyroskop ist nur nachgestellt getestet: bei 160 °/s 1,3–1,6° Abweichung statt 25,6°.
- **Nicht getestet:** echtes Gyroskop am Handy, iOS-Berechtigung, Akku und Last bei doppelt so vielen Abgleichen, Speicher über lange Läufe.
- Konflikt mit #23 an zwei Stellen in `web/index.html`: Verfeinern nach PnP und `CSV_COLS`.
  - Die `try/finally` aus #8 bleiben erhalten.
  - Reihenfolge der CSV-Spalten nach Übernahme-Reihenfolge, also `gyro`, `fps` vor `pnpSet`, wenn #8 zuerst kommt.

### 3.3 Panorama-Rückfall (PR #23)
- **Was:** PnP zuerst nur mit Rundgang-Merkmalen. Die gemischte Pose mit Panorama gilt nur, wenn sie
  - mindestens so viele Inlier hat und
  - höchstens 0,3 m von der Rundgang-Pose liegt.
- Neue CSV-Spalte `pnpSet` (0 = nur Rundgang, 1 = Rückfall auf alle Paare, 2 = alle Paare, passend zum Rundgang).
- **Gemessen:** Auf der heutigen Karte bleiben die Werte gleich (85/122, Median 0,16 m). Bei fehlenden Auto-Merkmalen verschwindet der Höhenversatz.
- **Nicht getestet:**
  - Handy und Feld;
  - Kaltstart ohne gespeicherten Bildwinkel (`fn`);
  - Testbilder von einem anderen Tag.

---

## 4. Danach (geplant, noch niemand dran)

Aus der Recherche (#12) als Issues angelegt. Sortierung, Nummern P1–P8 und Begründung stehen in `docs/recherche/` (PR #13).

| Issue | Thema | Baustelle |
|---|---|---|
| #15 | Position zwischen den Ortungen mit Lucas-Kanade nachführen | P1, Position steht still |
| #14 | AP3P im PnP-RANSAC und geführter Zweitabgleich | P3, Schnee und gestörte Bilder |
| #16 | iPhone-Härtung von Kamera, Zeitstempel und Anzeige | P4, iPhone noch nie getestet |
| #20 | Gyroskop-Tor nur für schwache Ortungen, One-Euro-Filter | P3/P6, falsche Ortungen |
| #18 | Aufnahme und Wiedergabe echter Handy-Läufe | P8, bessere Messung |
| #19 | Wiederfinden ohne Vorwissen über Abstimmung der Rundgang-Kameras | P2, heute 2,5–3,8 s |
| #17 | Schlanke OpenCV.js mit separater WASM-Datei | P5, 10 MB Ladegröße |
| #21 | Norden per Kompass, GPS in lokalem ENU | P7 |
| #22 | Versuche mit neu gebauter Karte (XFeat, TEBLID, Schwerkraft-ORB) | P3, Forschung |

Weiter offen aus `docs/05`:
- Rundgänge bei anderem Wetter und Licht in die Karte aufnehmen. Das ist der wichtigste Hebel gegen Schnee.
- Die Schwellen der schwachen Ortung an echten Schneedaten prüfen.
- Ein Markierungsbild mit Vorwissen liegt 8,7 m daneben.

Noch ohne Feldtest: v3.5, v3.6, v3.7, #23. Der letzte Feldtest war am 15.12. (22/24 Fixes, Median 0,14 m).

---

## 5. Pflege dieser Seite
- Wer einen PR öffnet, übernimmt oder schließt, ändert die Zeile in Abschnitt 2 und, falls nötig, die Schritte in Abschnitt 1.
- Lokale Arbeit, die noch nicht auf GitHub ist, steht hier mit „nur lokal“. Sonst sieht das nächste Modell sie nicht.
- Messwerte nur eintragen, wenn sie tatsächlich gemessen sind. Vermutungen als solche kennzeichnen.

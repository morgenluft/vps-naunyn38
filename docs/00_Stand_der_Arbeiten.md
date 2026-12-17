# 00 – Stand der Arbeiten

Diese Seite zeigt auf einen Blick, woran gerade gearbeitet wird, was auf eine Entscheidung wartet und was als Nächstes kommt. Wer an einem Thema arbeitet, trägt den Stand hier nach.
Zuletzt aktualisiert: **17.12.2026**, Claude (Opus 5.5).

---

## 1. Deine nächsten Schritte (Mensch)

Abhaken von oben nach unten. Was ein KI-Modell erledigen kann, steht in Teil C. Darum musst du dich nicht kümmern.

### A. Am Rechner, ca. 10 Minuten
Alles auf GitHub unter **Pull requests**: PR öffnen → **Merge pull request** → **Confirm merge**.

- [ ] **1. PR #10 übernehmen** (CI-Vorschau). Zuerst, weil sonst die Testlinks der anderen PRs nicht aktualisiert werden.
- [ ] **2. PR #11 übernehmen** (diese Statusseite).
- [ ] **3. PR #9 übernehmen** (Übergabe-Dokument, Messwerkzeuge). Die Prüfung empfiehlt die Übernahme.
- [ ] **4. Issue #1 schließen** (Issue öffnen → **Close issue**). Wurde mit PR #2 erledigt.
- [ ] **5. PR #8 noch nicht übernehmen.** Erst nach dem Feldtest (B).

### B. Draußen: Feldtest v3.7 (PR #8), ca. 20 Minuten
Vorher: Akku voll, Energiesparmodus **aus**.

- [ ] **6. Lauf 1, Standard:**
  `https://share.morgenluft.jetzt/vps/pr-8/?cv=/vps/opencv.js&data=/vps/pr-8/vps-daten/&v=d300eba`
- [ ] **7. Lauf 2, ohne Gyroskop**, derselbe Weg:
  derselbe Link mit `&gyro=0` am Ende.
- [ ] **8. Beim Gehen und Drehen achten auf:** Bleibt das Bild ruhig? Springt es? Geht die Spur verloren?
- [ ] **9. Nach jedem Lauf das Protokoll speichern** und beide CSV-Dateien einem Modell geben. Es vergleicht `gyro`, `lag` und `errBefore`.

Hinweis: Im PR steht noch ein Link mit `v=d45958d` (älterer Stand). Nimm den Link oben. Er erzwingt den aktuellen Stand `d300eba`.

### C. Entscheiden (nach dem Feldtest)
- [ ] **10. PR #8:** Läuft das Bild mit Gyroskop ruhiger und ohne neue Fehler, dann übernehmen. Sonst die Beobachtungen in den PR schreiben.
- [ ] **11. PR #4 (Karte Variante B):** schließen *oder* ein Modell beauftragen, sie auf den aktuellen Code zu setzen und erneut zu messen. (Am 15.12. hat sie mit altem Code im Feld die Spur verloren.)

### Das erledigen KI-Modelle (nur anstoßen)
- **Semantische Karte:** committen, fehlende Messungen und Gegenproben (Abschnitt 3.1). Ein Pull Request kommt erst, wenn die Messwerte eine Übernahme rechtfertigen.
- **Zweitprüfung durch Gemini** von #8, #9 und #11, wenn du das möchtest.
- **`CLAUDE.md` auf diese Seite verweisen lassen**, sobald #8 übernommen ist.

---

## 2. Überblick

Status: **wartet auf Mensch** (fertig, Übernahme oder Entscheidung offen) · **in Arbeit** · **geplant** · **erledigt**.

| Thema | Wo | Status | Nächster Schritt | Wer |
|---|---|---|---|---|
| v3.7: Takt-Fehler, weiches Nachführen, direktes Gyroskop | PR #8, `feat/v3.7-tracking-und-takt` | **wartet auf Mensch** | Feldtest (Standard gegen `&gyro=0`), dann übernehmen | Mensch |
| Übergabe-Dokument + Gehtest-Werkzeuge | PR #9, `docs/uebergabe-claude-code` | **wartet auf Mensch** (Prüfung: übernehmen) | übernehmen; Zweitprüfung durch Gemini wäre gut | Mensch / Gemini |
| Statusseite (diese Seite) | PR #11, `docs/stand-der-arbeiten` | **wartet auf Mensch** | übernehmen | Mensch |
| CI: Vorschau beim zweiten Push | PR #10, `fix/vorschau-deploy` | **wartet auf Mensch** | übernehmen, **vor** jedem PR mit neuen Kartendaten | Mensch |
| Karte Variante B (Ausreißer weg, keine Deduplizierung) | PR #4, `feat/karte-variante-b` | **wartet auf Entscheidung** | nur zusammen mit aktuellem Code (≥ v3.6) im Feld testen oder schließen | Mensch |
| Semantische Karte (Autos, Bäume, Boden ausblenden) | `feat/semantische-karte`, **nur lokal, nicht committet** | **in Arbeit** | committen; Gegenproben messen (siehe 3.1) | Claude |
| Recherche: vergleichbare Web-AR-Projekte | Issue #12, PR #13, `docs/recherche/` | **wartet auf Mensch** | Claude und Gemini fertig, gegenseitig geprüft. Folgeaufgaben: Issues #14–#22. PR #13 übernehmen, dann #12 schließen | Mensch |
| v3.4-Paket (Startzeit, Ratio-Test, Geh-Fix, iOS) | Issue #1 | **erledigt** mit PR #2 | Issue schließen | Mensch |
| Bereinigte Karte (24.583 Merkmale) | PR #3, `feat/kartenqualitaet` | abgelehnt (halbiert Treffer bei gestörten Bildern) | lokalen Branch bei Gelegenheit löschen | – |

Übernommen auf `main`: v3.4 (#2), Regeln zur Zusammenarbeit (#5), v3.5 (#6), v3.6 (#7). `main` steht auf `ac1de4e`.

---

## 3. Laufende Arbeiten im Detail

### 3.1 Semantische Karte (`feat/semantische-karte`)

**Ziel:** Merkmale nur von festen Bauteilen (Fassade, Mauer, Zaun, Mast, Schild). Kommt aus `docs/05`, Punkt A1 (Robustheit bei Wetter und geparkten Autos).

**Gebaut (lokal):**
- `pipeline/karte/mask_semantik.py`: Masken je Bild mit SegFormer-B0 (Cityscapes).
- `pipeline/tests/merkmal_klassen.py`: zeigt, auf welcher Bildklasse die Kartenmerkmale liegen.
- Neue Optionen, ohne Angabe wie bisher:
  - `sfm2.py --masks`
  - `builddb2.py --masks --spatial-neighbors`
  - `builddb5.py --no-ground --ymin`
  - `export_sichtbarkeit.py --src`
- `export_server.py` liest und schreibt JSON jetzt als UTF-8.
- `web/index.html` und das Kartenformat bleiben unverändert.

**Gemessen** (`karten_vergleich.py --modus raeumlich`, ohne Vorwissen; Rohdaten in `arbeit/karte_sem/`, nicht im Git):

| Karte | Merkmale | Rundgang klar | Rundgang gestört | Markierung klar | Markierung gestört | p90 Rundgang |
|---|---|---|---|---|---|---|
| bisher | 69.057 | 85/122 | 20/122 | 64/73 | 14/73 | 0,25 m |
| Kontrolle (neuer Code, ohne Optionen) | 69.104 | 86 | 20 | 62 | 14 | 0,25 m |
| maskiert | 70.434 | **69** | **0** | 63 | 16 | **0,62 m** |
| maskiert, ohne Boden-Panorama | 60.131 | 72 | 2 | **44** | 13 | 0,61 m |
| maskiert, räumliche Nachbarn | 79.485 | 74 | 1 | 61 | 16 | 0,63 m |

- 36 % der bisherigen Rundgang-Merkmale liegen auf geparkten Fahrzeugen.
- Die maskierte Karte ist auf den Rundgang-Testbildern deutlich schlechter. So ist sie **nicht übernehmbar**.
- **Vermutung (nicht gemessen):** Die Testbilder stammen vom selben Tag wie die Karte, mit denselben Autos. Der Test bevorzugt deshalb Auto-Merkmale.

**Nächste Schritte:**
1. Änderungen committen (bisher nur lokal).
2. Fehlende Messungen nachholen:
   - Variante `--ymin 1.2` ist gebaut, aber nicht gemessen.
   - Für die räumlichen Nachbarn fehlt `sicht80`.
   - Pflicht-Tests `pnptest2.py` / `markertest.py` laufen lassen.
3. Gegenproben:
   - nur Fahrzeuge und Personen maskieren;
   - Erosion 0 oder 3 px statt 9.
   - Dafür braucht `mask_semantik.py` eine einstellbare Klassenliste und je Variante einen eigenen Maskenordner.
4. **Testbilder von einem anderen Tag** (andere Autos) aufnehmen. Nur damit lässt sich die Vermutung prüfen.
5. Kleinigkeiten:
   - Tabellen als UTF-8 schreiben (die `.md` in `arbeit/karte_sem/` haben kaputte Umlaute).
   - `export_sichtbarkeit.py` liest `frame.json` noch ohne `encoding`.
   - Erklären, warum db2 21 Merkmale weniger hat (51.084 statt 51.105).
6. PR-Vorschlag: Werkzeuge und Messergebnis übernehmen, die Karte auf dem Server bleibt die bisherige. Die Gegenproben kommen in ein Issue.

### 3.2 v3.7 (PR #8)
- **Fertig und geprüft:** Takt-Fehler behoben, adaptiver Takt (400 / 900 / 500 ms), weich nachgeführte Anzeige, direktes Gyroskop mit Rückfall, gemerkter Lag.
- Die Gyroskop-Daten sind nur nachgestellt: 160 °/s ergibt 1,3–1,6° Abweichung statt 25,6°.
- **Nicht getestet:** echtes Gyroskop am Handy, iOS-Berechtigung, Akku und Last bei doppelt so vielen Abgleichen, Speicher über lange Läufe.

---

## 4. Danach (geplant, noch niemand dran)

Aus `docs/05_Offene_Punkte_und_Ideen.md`, nach Nutzen:

| Nr. | Thema | Bemerkung |
|---|---|---|
| A1 | Weitere Rundgänge bei anderem Wetter/Licht in die Karte | wichtigster Hebel gegen Schnee (70–80 % weniger Treffer) |
| A3 | Wiederfinden ohne Vorwissen schneller (Bag-of-Words, Kompass) | heute 2,5–3,8 s |
| A4 | Schwellen der schwachen Ortung an echten Schneedaten prüfen | bisher nur künstlich gestört |
| B2 | Optisches Tracking zwischen Abgleichen (Lucas-Kanade) | Position steht zwischen den Fixes still |
| D1 | **iPhone/Safari testen** | noch nie auf einem iPhone gelaufen |
| E2 | Norden bestimmen | Voraussetzung für Kompass-Vorfilter und GPS |
| – | Markierungsbild mit Vorwissen 8,7 m falsch | offener Ausreißer aus v3.6 |

Aus der Recherche (#12) als Issues angelegt, noch niemand dran: #14 AP3P + geführter Zweitabgleich · #15 Lucas-Kanade zwischen den Ortungen · #16 iPhone-Härtung · #17 schlanke OpenCV.js · #18 Aufnahme/Wiedergabe echter Läufe · #19 Wiederfinden über Kamera-Abstimmung · #20 Gyroskop-Tor + One-Euro · #21 Kompass/GPS · #22 Versuche mit neu gebauter Karte.

Noch ohne Feldtest: v3.5, v3.6, v3.7. Der letzte Feldtest war am 15.12. (22/24 Fixes, Median 0,14 m).

---

## 5. Pflege dieser Seite
- Wer einen PR öffnet, übernimmt oder schließt, ändert die Zeile in Abschnitt 1.
- Lokale Arbeit, die noch nicht auf GitHub ist, steht hier mit „nur lokal“. Sonst sieht das nächste Modell sie nicht.
- Messwerte nur eintragen, wenn sie tatsächlich gemessen sind. Vermutungen als solche kennzeichnen.

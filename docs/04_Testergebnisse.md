# 04 – Testergebnisse

Testhandy: Android mit Chrome. Die Weitwinkelkamera ist defekt, im Browser kommt das Bild der Hauptkamera, 44,6° horizontaler Bildwinkel. Alle Feldtests fanden auf dem Platz Naunynstraße 38 statt.

**Wichtigstes Maß:** `errBefore`. Das ist der Winkel, um den die Sensorvorhersage beim nächsten Bildabgleich danebenlag – also der Fehler, den der Nutzer in der Überlagerung sieht.

## Labortests (Python, Headless-Chrome)

| Test | Ergebnis |
|---|---|
| Nur Drehung gegen Panorama, 73 versetzte Testbilder aus dem Drehvideo | 73/73 gefunden, Median 1,7°, 90 % unter 3,5° |
| PnP, Rundgang-Bilder gegen db5 (122 Bilder) | 82/122 geortet, Positionsfehler Median 0,18 m, 90 % unter 0,27 m, ein Ausreißer mit 49 m. Ausfälle bei schnellen Schwenks und Nahaufnahmen. Etwa 330 ms pro Bild in Python. |
| PnP, Bilder des Drehvideos (Soll: Markierung) | 65/73 geortet, Position (0,00; 1,74; 0,01) in alter Skala. Ausfälle nur steil nach oben. |
| Seite 3.0 headless, Standbild Markierung | (0,0; 1,75; 0,0), 234 passende Punkte, 1,5 px, Bildwinkel 1,529 (Soll 1,530) |
| Seite 3.0 headless, Rundgang-Bilder | 3 cm bzw. 25 cm Abweichung zur Karte |
| Bildwinkel-Schätzung über kleinsten Rückprojektionsfehler (19 Bilder) | Start 8 % daneben → Median 1,512–1,534 (Soll 1,529) |
| Seite 3.1 headless mit falschem Startwert fn = 1,40 bzw. 1,66 | Läuft nach 5–10 Abgleichen auf 1,537 bzw. 1,529 ein |
| Seite 3.3 headless, Bild künstlich gestört (Unschärfe, wenig Kontrast, Rauschen) | 20/24 Abgleiche übernommen, davon 6 als „schwach“; Position bis 0,1 m daneben; Wechsel auf 2000 Merkmale funktioniert |

## Feldtests

| Datum, Version | Protokoll | Ergebnis |
|---|---|---|
| 07.12., v1 (nur Drehung, Panorama) | `2026-12-07_test1_v1.csv` | 97 % Ortungen. Stillstand 0,3°, beim Drehen 2,3° (max. 8,6°). |
| 09.12., v2 (Drehung, Sensorfusion mit Lag, Bildwinkel- und k1-Suche) | `2026-12-09_test2_v2.csv` | Drehen 1,75° (max. 3,7°), Stillstand 0,86°. Schlechter, weil die k1-Suche bei −0,12 hängen blieb. Lag 100–170 ms. Nach 17 s Pause sprang der Sensor um ca. 83°, und die Lag-Schätzung wurde verfälscht. 2 m neben der Markierung keine Ortung mehr (nur Drehung). |
| 10.12., v3.0 (PnP gegen 3D-Karte) | Bildreihen `2026-12-10_test3_*` | Ortung lief durchgehend (40–80 Punkte, 1,3–1,9 px, 0,5–2,4 s). **Fehler:** Die Bildwinkel-Grobsuche lieferte je nach Moment 41,5° oder 44,6°. Mit 41,5° lag die Position 1,2–1,7 m daneben und die Höhe schwankte zwischen 1,2 und 1,9 m. Kartenpunkte zu groß, Boden zugedeckt. Sensorsprung nach Pause wurde abgefangen. |
| 10.12., v3.0 aus dem Browser-Cache, Bildwinkel 44,6° gespeichert | kein CSV (Akku leer), Bildreihe `test4` | Position an der Markierung 0,0–0,1 m daneben, Höhe 1,71–1,79 m (alte Skala). Fehler vor der Korrektur: Stillstand 1,8°, Drehen 2,0–2,4°. Gegangen bis 8 m von der Markierung. **Bestätigt:** Der falsche Bildwinkel war die Ursache der Positionsfehler. |
| 11.12., v3.2, **Schnee** | `2026-12-11_test5_v32_schnee.csv` | Nur 6 von 31 Abgleichen übernommen. Pro Bild nur 20–40 Paare (sonst 120–150), weil die Karte ohne Schnee aufgenommen wurde. Übernommene Ortungen stimmten: 0,0–0,2 m, Fehler vor der Korrektur 0,5–1,0° langsam und 2,3–3,4° bei ~30°/s. Viele Abgleiche waren plausibel (Höhe 1,8 m, 1,2–1,6 px), wurden aber nur wegen weniger als 25 Punkten verworfen. Energiesparmodus: 2,5–2,9 s pro Abgleich. Auf der Straße außerhalb der Karte kaum Treffer. → Version 3.3 |

## Beobachtungen

- **Genauigkeit:** Die Ortung selbst ist gut, unter 0,2 m und etwa 1°. Den größeren sichtbaren Fehler macht die Sensorvorhersage zwischen zwei Abgleichen, vor allem beim schnellen Drehen (2–3,5°). Ursachen sind der Lag-Rest und die Drift des Sensors.
- **Rechenzeit:** 0,3–0,5 s auf dem Laptop (headless, ohne GPU). Auf dem Handy 0,5–2,6 s mit Ausschnitt in Blickrichtung, 2,5–3 s ohne Ausschnitt oder im Energiesparmodus. Der Abgleich gegen den gesamten Datenbestand (kNN per Brute Force) kostet am meisten.
- **Bildwinkel** muss stimmen: 7 % Fehler ergaben 1–1,5 m Positionsfehler entlang der Blickachse.
- **Maßstab:** Die Augenhöhe war mit der geschätzten Skala 1,75 m, nach der Korrektur 1,54 m.

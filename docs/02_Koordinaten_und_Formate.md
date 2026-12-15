# 02 – Koordinatensysteme und Dateiformate

Matrizen sind überall **zeilenweise** gespeichert (row-major, 9 Zahlen).

## Koordinatensysteme

| Name | Achsen | Wo verwendet |
|---|---|---|
| **Kamera (OpenCV)** | x rechts, y unten, z nach vorn | PnP, Projektion, Kameradaten |
| **Panorama-Welt** | wie die Kamera des ersten Drehvideo-Bilds nach Horizontausgleich: x rechts, **y unten**, z vorn | `cams.json`, `pose.json`, `ref.json`, `ref_rays.bin`, `pano.jpg` |
| **Lokaler Kartenrahmen** | rechtshändig: Ursprung = Boden unter der Markierung, **y nach oben**, x und z waagerecht; Meter | `map_*`, alle Positionen der Seite |
| **COLMAP-Welt** | beliebig, aus der SfM | `daten/karte/colmap_modell` |
| **Sensorwelt** | Erde (Ost, Nord, oben) laut `deviceorientation` | nur intern, über `C` angebunden |

### COLMAP → lokal

Gegeben ist `frame.json` mit `scale`, `up`, `ground` und `ref_center`. Dann gilt:

```python
e1 = cross(up, [0,0,1]); e1 /= |e1|
e2 = cross(up, e1)
o  = ref_center - ((ref_center·up) - ground) * up     # Fußpunkt unter dem Standpunkt
Mw = [e1, up, -e2]                                    # Zeilen
X_lokal = Mw · (X_colmap - o) * scale
R_c2l   = Mw · R_cw^T                                 # R_cw = COLMAP cam_from_world
```

- `scale` ist im Paket schon korrigiert: 1,6589 m pro Einheit. Der ursprüngliche Wert war 1,8702 und wurde aus einer angenommenen Kamerahöhe von 1,5 m beim Gehen geschätzt.
- Korrigiert wurde mit dem Faktor 0,887. Grundlage: Die Strecke von der Markierung zur gelben Fassade misst laut Google Maps 20 m, in der Karte waren es 22,5 m.
- Die korrigierte Augenhöhe an der Markierung beträgt 1,54 m.

### Panorama → lokal

`A_pano2local.npy` (3×3) bildet Richtungen der Panorama-Welt auf den lokalen Rahmen ab.

- A ist der gemittelte Wert über 29 Referenzbilder, die Streuung beträgt etwa 1°.
- Die Seite nutzt `A^T · R_c2l`, um Panorama und Kanten an der Markierung zu überlagern.

### Markierung

- `marker_local.npy` und `map_meta.marker` enthalten die Kameraposition des Drehvideos im lokalen Rahmen: (0; 1,54; 0) m.
- x und z sind nach Definition 0, weil der Ursprung genau darunter liegt.

### Equirektangulares Panorama (4096×2048)

- Waagerecht: u = (lon + π)/(2π), mit lon = atan2(dx, dz) in der Panorama-Welt.
- Senkrecht: v = (π/2 − lat)/π, mit lat = asin(−dy).
- Bildmitte (lon = 0) ist die Blickrichtung am Anfang des Drehvideos. Norden ist nicht bestimmt.

### Sensor (Seite)

```
Rd  = Rz(α)·Rx(β)·Ry(γ)        # deviceorientation, Grad → rad
Rd  = Rd · Rz(-Bildschirmwinkel)
R_s = Rd · diag(1,-1,-1)       # Kamera → Erde
R   = C · R_s(t - lag)         # Kamera → lokal
```

## Dateien, die die Seite lädt (`daten/server_vps-daten/`)

| Datei | Format |
|---|---|
| `map_meta.json` | `n` (Zahl der Merkmale), `npts`, `created` (Versionskennung für den Browser-Cache), `marker` [x, y, z], `A` (9 Werte, Panorama → lokal), `pins` [{name, x, y, z, dist}], `walk` [[x, y, z], …] (Rundgang, jeder 2. Punkt), `note`, `scale_note`; ab v3.6 zusätzlich `cams` [[x, y, z, fx, fy, fz], …] (Mitte und Blickrichtung der Rundgang-Kameras, lokaler Rahmen, Einheitsvektor) und `src_pano` (65535) |
| `map_src.bin` | ab v3.6, optional: n × uint16 little-endian, je Merkmal die Nummer der Aufnahme-Kamera in `cams`; `src_pano` (65535) = Panorama-Merkmal, gesehen vom Standpunkt der Markierung. Erzeugt mit `pipeline/karte/export_sichtbarkeit.py`. Fehlt die Datei, prüft die Seite wie bis v3.5 nur den Sichtkegel. |
| `map_desc.bin` | n × 32 Byte, ORB-Deskriptoren (uint8), Reihenfolge wie `map_xyz.bin` |
| `map_xyz.bin` | n × 3 float32 little-endian, 3D-Lage jedes Merkmals im lokalen Rahmen (m) |
| `map_pts.bin` | Punkte für die Überlagerung und den Lageplan, je 10 Byte: int16 x, y, z in **cm**, dazu uint8 r, g, b und 1 Byte Füllung; 33.285 Punkte |
| `pano.jpg` | Panorama 4096×2048 (für die Ebene „Panorama“) |
| `edges.png` | Kantenbild, gleiche Abbildung, Alphakanal = Kante (Ebene „Kanten“) |

Herkunft der 69.057 Merkmale in `map_desc/xyz`:

- **51.105** stammen aus dem Rundgang: ORB-Merkmale (1500 pro Bild) wurden zwischen Rundgang-Bildern mit 2, 4 und 6 Bildern Abstand trianguliert (`builddb2.py`).
- **17.952** stammen aus dem Panorama: ORB-Merkmale des Drehvideos. Ihre Tiefe kommt von Kartenpunkten in derselben Richtung (innerhalb von 0,8°) oder, falls es keine gibt, aus dem Schnitt mit der Bodenebene (`builddb5.py`).

## Referenzdaten des Drehvideos (`daten/referenz_panorama/`)

| Datei | Inhalt |
|---|---|
| `ref.json` | `w` = 720, `h` = 1280, `f` = 1101,98 px, `k1` = −0,04805 (radial), `frames` [{t: Zeit im Video in s, R: Kamera → Panorama-Welt}], `pins` [{name, lon, lat}] in Grad |
| `cams.json` | Ausgleichsrechnung pro Schlüsselbild (vor dem Horizontausgleich) |
| `pose.json` | `Rs` (Drehungen nach Horizontausgleich), `focal`, `frames` |
| `frame_times.json` | Genaue Zeiten der Schlüsselbilder. **Achtung:** `ffmpeg fps=1` nimmt Bilder bei etwa k + 0,49 s, nicht bei k s. |
| `ref_desc.bin`, `ref_rays.bin`, `ref_meta.json` | v2-Daten: 37.000 ORB-Deskriptoren (32 Byte) mit Sehstrahl (3 × float32, Panorama-Welt). Bild 4096×2048. Wird von `builddb5.py` gebraucht. |
| `Naunynstr38_Referenz_360_4096.jpg` | das Panorama |

## Karte (`daten/karte/`)

| Datei | Inhalt |
|---|---|
| `colmap_modell/` | COLMAP-Binärmodell (`cameras.bin`, `images.bin`, `points3D.bin`, `frames.bin`, `rigs.bin`): 256 Bilder (227 `w_*` + 29 `r_*`), 35.710 Punkte, Fehler im Mittel 0,495 px, Kamera SIMPLE_RADIAL mit f ≈ 1090 und k ≈ 0,026 bei 720×1280 |
| `frame.json` | Rahmen (siehe oben), Maßstab korrigiert |
| `A_pano2local.npy` | 3×3 |
| `marker_local.npy` | (3,), Maßstab korrigiert |
| `db2_desc.npy`, `db2_xyz.npy`, `db2_src.npy` | Rundgang-Merkmale (`src` = Nummer des Quellbilds), xyz korrigiert |
| `db5_desc.npy`, `db5_xyz.npy` | Endgültige Datenbank, identisch mit `map_desc/xyz` |
| `pairs.txt` | Bildpaare für den COLMAP-Abgleich |

Bildnamen: `w_NNNN.jpg` sind Rundgang-Bilder bei 2 fps (Bild i liegt bei etwa (i−1)/2 s). `r_NNN.jpg` sind Referenzbilder aus dem Drehvideo (`r_k` entspricht Schlüsselbild k aus `pose.json`).

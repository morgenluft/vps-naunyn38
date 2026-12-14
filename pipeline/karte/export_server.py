"""Erzeugt die Dateien, die die Web-Seite vom Server lädt (Ordner /vps-daten/):
  map_desc.bin  n×32 uint8      ORB-Deskriptoren          (= db5_desc.npy)
  map_xyz.bin   n×3 float32 LE  3D-Lage im lokalen Rahmen (= db5_xyz.npy, Meter)
  map_pts.bin   je 10 Byte: int16 x,y,z in cm (LE), uint8 r,g,b, 1 Byte 0   Punkte für Überlagerung/Lageplan
  map_meta.json n, npts, created, marker, A, pins, walk, note
pano.jpg und edges.png kommen aus dem Panorama-Schritt und werden nur kopiert, falls angegeben.

Filter für map_pts (rekonstruiert, ergibt exakt die 33.285 Punkte der Version vom 09.12.):
  COLMAP-Punkte mit Rückprojektionsfehler < 2 px, Spur ≥ 3 Bilder,
  im lokalen Rahmen  ymin < y < ymax  und  |x| < hmax, |z| < hmax.
  Ursprüngliche Grenzen in alter Skala: −1 / 30 / 90 m. In der aktuellen Skala (×0,887): −0,887 / 26,61 / 79,83 m
  (Standard dieses Skripts). Andere Skala: Grenzen mit --bound-factor anpassen.

Messpunkte: Richtung lon/lat aus ref.json (Panorama-Welt) -> lokal mit A; Position = Markierung + dist · Richtung,
  dist aus pins.json (von Hand gesetzt). Mit --pin-depth werden Tiefen stattdessen aus db5-Punkten innerhalb
  von 1° um den Strahl geschätzt (Median), falls vorhanden.
Rundgang (walk): Kamerazentren der Rundgang-Bilder w_* nach Namen sortiert, jedes 2. Bild.

Aufruf (aus dem Paketordner):
  python pipeline/karte/export_server.py --karte daten/karte --ref daten/referenz_panorama/ref.json \
      --pins pipeline/karte/pins.json --out out_vps-daten --copy daten/server_vps-daten/pano.jpg daten/server_vps-daten/edges.png
"""
import argparse, json, math, os, shutil, datetime, numpy as np, pycolmap, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_frame import to_local_fn

def ray(A, lon, lat):
    lo, la = math.radians(lon), math.radians(lat)
    return A @ np.array([math.cos(la) * math.sin(lo), -math.sin(la), math.cos(la) * math.cos(lo)])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--karte', required=True, help='Ordner mit colmap_modell/, frame.json, A_pano2local.npy, marker_local.npy, db5_*.npy')
    ap.add_argument('--ref', required=True, help='ref.json (Pins lon/lat)')
    ap.add_argument('--pins', required=True, help='pins.json (Entfernungen)')
    ap.add_argument('--out', required=True)
    ap.add_argument('--copy', nargs='*', default=[], help='weitere Dateien unverändert kopieren (pano.jpg, edges.png)')
    ap.add_argument('--max-err', type=float, default=2.0); ap.add_argument('--min-track', type=int, default=3)
    ap.add_argument('--ymin', type=float, default=-1.0); ap.add_argument('--ymax', type=float, default=30.0); ap.add_argument('--hmax', type=float, default=90.0)
    ap.add_argument('--bound-factor', type=float, default=0.887, help='Grenzen ymin/ymax/hmax (alte Skala) mal diesen Faktor')
    ap.add_argument('--pin-depth', action='store_true')
    ap.add_argument('--created', help='Versionskennung (Standard: jetzt). Ändern zwingt Browser, die Karte neu zu laden.')
    a = ap.parse_args()
    K = a.karte; os.makedirs(a.out, exist_ok=True)
    frame = json.load(open(os.path.join(K, 'frame.json'))); T, Mw = to_local_fn(frame)
    A = np.load(os.path.join(K, 'A_pano2local.npy')); mk = np.load(os.path.join(K, 'marker_local.npy'))
    D = np.load(os.path.join(K, 'db5_desc.npy')).astype(np.uint8); X = np.load(os.path.join(K, 'db5_xyz.npy')).astype('<f4')
    assert D.shape[1] == 32 and len(D) == len(X)
    D.tofile(os.path.join(a.out, 'map_desc.bin')); X.tofile(os.path.join(a.out, 'map_xyz.bin'))
    colmap_dir = os.path.join(K, 'colmap_modell')
    if not os.path.isdir(colmap_dir):
        colmap_dir = os.path.join(K, 'sparse3', '0')
    r = pycolmap.Reconstruction(colmap_dir)
    pts = list(r.points3D.values())
    P = T(np.array([p.xyz for p in pts])); E = np.array([p.error for p in pts]); L = np.array([p.track.length() for p in pts])
    C = np.array([p.color for p in pts], dtype=np.uint8)
    f = a.bound_factor
    m = (E < a.max_err) & (L >= a.min_track) & (P[:, 1] > a.ymin * f) & (P[:, 1] < a.ymax * f) & (np.abs(P[:, 0]) < a.hmax * f) & (np.abs(P[:, 2]) < a.hmax * f)
    Pi = np.round(P[m] * 100).astype('<i2')
    rec = np.zeros((m.sum(), 10), np.uint8)
    rec[:, 0:6] = Pi.view(np.uint8).reshape(-1, 6); rec[:, 6:9] = C[m]
    rec.tofile(os.path.join(a.out, 'map_pts.bin'))
    ref = json.load(open(a.ref)); pinsdef = {p['name']: p for p in json.load(open(a.pins))['pins']}
    pins = []
    for p in ref['pins']:
        d = ray(A, p['lon'], p['lat']); dist = pinsdef[p['name']]['dist']
        if a.pin_depth:
            V = X.astype(float) - mk; dd = np.linalg.norm(V, axis=1); ca = (V @ d) / np.maximum(dd, 1e-9)
            sel = (ca > math.cos(math.radians(1.0))) & (dd > 1)
            if sel.sum() >= 5: dist = float(np.median(dd[sel]))
        x = mk + dist * d
        pins.append({'name': p['name'], 'x': round(float(x[0]), 5), 'y': round(float(x[1]), 5), 'z': round(float(x[2]), 5), 'dist': round(float(dist), 1)})
    walk = []
    for im in sorted(r.images.values(), key=lambda im: im.name):
        if not im.name.startswith('w_'): continue
        cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
        R = cw.rotation.matrix(); walk.append(T(-R.T @ np.array(cw.translation))[0])
    walk = [[round(float(v), 3) for v in w] for w in walk[::2]]
    meta = {'n': int(len(D)), 'npts': int(m.sum()), 'created': a.created or datetime.datetime.now().isoformat(timespec='seconds'),
            'marker': [round(float(v), 6) for v in mk], 'A': [round(float(v), 7) for v in A.flatten()], 'pins': pins, 'walk': walk,
            'note': f"lokaler Rahmen: Ursprung Boden unter der Markierung, y nach oben, Meter (scale {frame['scale']:.4f} m/Einheit)"}
    json.dump(meta, open(os.path.join(a.out, 'map_meta.json'), 'w'), ensure_ascii=False)
    for c in a.copy: shutil.copy(c, a.out)
    print(f"{meta['n']} Merkmale, {meta['npts']} Punkte, {len(pins)} Pins, {len(walk)} Rundgang-Punkte -> {a.out}")

if __name__ == '__main__':
    main()

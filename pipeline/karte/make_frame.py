"""Bestimmt den lokalen Kartenrahmen (frame.json) aus dem COLMAP-Modell.

  up         = Mittel der Kamera-"oben"-Richtungen aller Bilder (−y-Achse der Kamera in der Welt).
               Annahme: Handy wird beim Filmen im Mittel aufrecht gehalten.            [exakt wie Original]
  ref_center = Mittel der Kamerazentren der Referenzbilder r_* (= Standpunkt Markierung). [exakt wie Original]
  ground     = Bodenhöhe entlang up: häufigste Höhe (Histogramm, 2 cm Klassen, nach Glättung)
               der Kartenpunkte im Umkreis --ground-radius um die Markierung und mind. 0,3 Einheiten
               unter den Kameras. (Original-Filterregel unbekannt; dieses Verfahren weicht ca. 2–5 cm ab.)
  scale      = Meter pro COLMAP-Einheit, eine der Varianten:
               --cam-height H : Median der Rundgang-Kamerahöhen über Boden = H Meter (Original: H = 1,5)
               --scale S      : direkt
               --scale-factor F wird danach multipliziert (Korrektur nach Messung, aktuell 0,887:
               Markierung–gelbe Fassade 20 m laut Google Maps statt 22,5 m).

Lokaler Rahmen: e1 = up × (0,0,1) normiert, e2 = up × e1, Achsen (e1, up, −e2), Ursprung = Fußpunkt unter ref_center.

Aufruf:  python make_frame.py --model daten/karte/colmap_modell --out frame.json --cam-height 1.5 --scale-factor 0.887
"""
import argparse, json, numpy as np, pycolmap

def cam_center_and_down(im):
    cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
    R = cw.rotation.matrix(); t = np.array(cw.translation)
    return -R.T @ t, R.T @ np.array([0, 1.0, 0])

def make_frame(model, cam_height=1.5, scale=None, scale_factor=1.0, ground_radius=10.0):
    r = pycolmap.Reconstruction(model)
    C, Dn, isref = [], [], []
    for im in r.images.values():
        c, d = cam_center_and_down(im); C.append(c); Dn.append(d); isref.append(im.name.startswith('r_'))
    C, Dn, isref = np.array(C), np.array(Dn), np.array(isref)
    up = -Dn.mean(0); up /= np.linalg.norm(up)
    ref_center = C[isref].mean(0)
    P = np.array([p.xyz for p in r.points3D.values()])
    h = P @ up; hr = ref_center @ up
    hor = P - np.outer(h, up); rch = ref_center - hr * up
    m = (np.linalg.norm(hor - rch, axis=1) < ground_radius) & (h < hr - 0.3)
    hist, edges = np.histogram(h[m], bins=np.arange(h[m].min(), hr, 0.02))
    hist = np.convolve(hist, np.ones(5) / 5, mode='same')
    ground = float(edges[hist.argmax()] + 0.01)
    if scale is None:
        hw = np.median(C[~isref] @ up)
        scale = cam_height / (hw - ground)
    scale *= scale_factor
    return {'scale': float(scale), 'up': up.tolist(), 'ground': ground, 'ref_center': ref_center.tolist(),
            'hinweis': f'scale = Meter pro COLMAP-Einheit (Kamerahöhe {cam_height} m, Faktor {scale_factor})'}

def to_local_fn(frame):
    """Gibt T(X) (COLMAP -> lokal, Meter) und Mw zurück, wie in allen Pipeline-Skripten."""
    s = frame['scale']; up = np.array(frame['up']); g = frame['ground']; rc = np.array(frame['ref_center'])
    e1 = np.cross(up, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(up, e1)
    o = rc - ((rc @ up) - g) * up
    Mw = np.stack([e1, up, -e2])
    return (lambda X: ((np.atleast_2d(X) - o) @ Mw.T) * s), Mw

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--model', required=True); ap.add_argument('--out', default='frame.json')
    ap.add_argument('--cam-height', type=float, default=1.5); ap.add_argument('--scale', type=float)
    ap.add_argument('--scale-factor', type=float, default=1.0); ap.add_argument('--ground-radius', type=float, default=10.0)
    ap.add_argument('--compare', help='vorhandene frame.json zum Vergleich')
    a = ap.parse_args()
    f = make_frame(a.model, a.cam_height, a.scale, a.scale_factor, a.ground_radius)
    json.dump(f, open(a.out, 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(f, indent=1, ensure_ascii=False))
    if a.compare:
        g = json.load(open(a.compare)); u0 = np.array(g['up'])
        print('Vergleich: up %.3f°, ref_center %.4f Einh., ground %+.3f Einh. (= %+.1f cm), scale %.4f statt %.4f' % (
            np.degrees(np.arccos(np.clip(u0 @ np.array(f['up']), -1, 1))), np.linalg.norm(np.array(g['ref_center']) - f['ref_center']),
            f['ground'] - g['ground'], (f['ground'] - g['ground']) * g['scale'] * 100, f['scale'], g['scale']))

"""Auswertung des Gehtests (gehtest.py) als Markdown-Tabelle.

Sollweg = Kameramitten der Rundgang-Bilder w_NNNN (COLMAP-Modell, lokaler Rahmen).
- Fix zum Weg: Abstand jeder angenommenen Ortung zum Sollweg; angezeigt: Positionsverlauf 1 × pro s
- Höhenfehler: angezeigte Höhe gegen die Höhe des nächsten Wegpunkts
- Anzeige-Schritte: Sprung der angezeigten Position von einem Bild zum nächsten

  python pipeline/tests/geh_auswertung.py testergebnisse/geh_v36.json testergebnisse/geh_v37.json --arbeit arbeit/karte
"""
import argparse, json, os, sys, numpy as np, pycolmap
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'karte'))
from make_frame import to_local_fn
ap = argparse.ArgumentParser(); ap.add_argument('json', nargs='+'); ap.add_argument('--arbeit', default='arbeit/karte'); A = ap.parse_args()
T, _ = to_local_fn(json.load(open(os.path.join(A.arbeit, 'frame.json'))))
r = pycolmap.Reconstruction(os.path.join(A.arbeit, 'sparse3', '0')); W = []
for im in sorted(r.images.values(), key=lambda i: i.name):
    if not im.name.startswith('w_'): continue
    cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
    R = cw.rotation.matrix(); W.append(T(-R.T @ np.array(cw.translation))[0])
W = np.array(W)
CUM = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))])
def near(p, mit_station=False):
    p = np.asarray(p, float); best = (1e9, None, 0)
    for k, (a, b) in enumerate(zip(W[:-1], W[1:])):
        ab = b - a; t = np.clip((p - a) @ ab / max(ab @ ab, 1e-12), 0, 1); q = a + t * ab; d = np.linalg.norm(p - q)
        if d < best[0]: best = (d, q, CUM[k] + t * np.linalg.norm(ab))
    return best if mit_station else best[:2]
def st(v): v = np.array(v); return f"{np.median(v):.2f} / {np.percentile(v,90):.2f} / {v.max():.2f}" if len(v) else '–'
print('| Lauf | Abgleiche / geortet | übernommen | festgehalten / Höhe gehalten | Sicht / Kegel / ganz | Kandidaten (Median) | ms Median / p90 | Fix zum Weg m (Med/p90/max) | angezeigt zum Weg m | Höhenfehler angezeigt m | Weg erreicht m (von %.0f) | Bilder | Anzeige-Schritte > 5 cm / größter Schritt m |' % CUM[-1])
print('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for f in A.json:
    d = json.load(open(f)); L = d['log']; ok = [x for x in L if x['ok']]
    tr = [p for p in d['track'] if p]; ms = [x['ms'] for x in L if x.get('ms')]
    fx = [near(x['p'])[0] for x in ok]; dd = [near(p) for p in tr]
    art = [x.get('art') for x in L]
    print(f"| {os.path.basename(f)[4:-5] if os.path.basename(f).startswith('geh_') else os.path.basename(f)} | {len(L)} / {len(ok)} | {sum(1 for x in ok if not x['held'])} | {sum(x['held'] for x in L)} / {sum(x['yheld'] for x in L)} | "
          f"{art.count(2)} / {art.count(1)} / {art.count(0)} | {int(np.median([x['sub'] for x in L if x.get('sub')])) if any(x.get('sub') for x in L) else '–'} | "
          f"{int(np.median(ms))} / {int(np.percentile(ms,90))} | {st(fx)} | {st([a for a,_ in dd])} | {st([abs(p[1]-q[1]) for p,(_,q) in zip(tr,dd)])} | {max([near(x['p'], True)[2] for x in ok] or [0]):.1f} | {d.get('frames','–')} | {sum(1 for v in d.get('steps',[]) if v > 0.05)} / {max(d.get('steps',[0]) or [0]):.2f} |")

"""Vergleicht Karten (Server-Format map_desc.bin/map_xyz.bin) auf denselben Testbildern – gemeinsamer Maßstab für alle Modelle.

Ortet die 122 zurückgehaltenen Rundgang-Testbilder (q/, mit Sollposition aus dem COLMAP-Modell) und/oder die 73
Markierungsbilder (qd/, Soll = Markierung) – jeweils klar und künstlich gestört (Unschärfe, wenig Kontrast, Rauschen
als Ersatz für Schnee/Dämmerung). Abgleich wie im Browser: ORB 1000, Ratio-Test klassisch (3.3) oder räumlich (3.4),
PnP-RANSAC EPNP 4 px, Annahme ab 25 Inliern und Höhe 0,3–3,2 m.

  python pipeline/arbeitsordner_anlegen.py --work arbeit
  python pipeline/tests/karten_vergleich.py --arbeit arbeit/karte \
      --karte bisher=daten/server_vps-daten --karte neu=out_vps-daten --modus raeumlich --set q m

Ausgabe je Karte/Modus/Bildsatz: geortet, Median Paare/Inlier, Fehler Median/p90/max (m), ms pro Bild.
Ergebnisse bitte als Tabelle in den Pull Request schreiben (siehe CLAUDE.md, Zusammenarbeit).
"""
import argparse, glob, json, os, sys, time
import cv2, numpy as np, pycolmap
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'karte'))
from make_frame import to_local_fn

def degrade(img, rng):
    g = cv2.GaussianBlur(img, (0, 0), 2.9)
    g = cv2.convertScaleAbs(g, alpha=0.36, beta=33)
    g = g.astype(np.int16) + rng.normal(0, 18.7, g.shape).astype(np.int16)
    return np.clip(g, 0, 255).astype(np.uint8)

def match(bf, de, D, X, mode):
    if mode == 'klassisch':
        return [(a.queryIdx, a.trainIdx) for a, b in (m for m in bf.knnMatch(de, D, k=2) if len(m) == 2) if a.distance < 0.8 * b.distance]
    out = []
    for mv in bf.knnMatch(de, D, k=6):
        if len(mv) < 2: continue
        a = mv[0]
        if a.distance > 64: continue
        b = next((c for c in mv[1:] if np.sum((X[c.trainIdx] - X[a.trainIdx])**2) > 0.0625), None)
        if b is not None and not (a.distance < 0.8 * b.distance): continue
        out.append((a.queryIdx, a.trainIdx))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--arbeit', required=True, help='Arbeitsordner karte/ (q/, qd/, sparse3/0, frame.json)')
    ap.add_argument('--karte', action='append', required=True, help='NAME=ORDNER mit map_desc.bin und map_xyz.bin (mehrfach)')
    ap.add_argument('--modus', nargs='+', default=['raeumlich'], choices=['klassisch', 'raeumlich'])
    ap.add_argument('--set', nargs='+', default=['q', 'm'], choices=['q', 'm'], help='q = Rundgang-Testbilder, m = Markierung')
    ap.add_argument('--nur-klar', action='store_true')
    a = ap.parse_args()
    W = a.arbeit
    fr = json.load(open(os.path.join(W, 'frame.json'))); T, _ = to_local_fn(fr)
    r = pycolmap.Reconstruction(os.path.join(W, 'sparse3', '0')); fx, cx, cy, k = list(r.cameras.values())[0].params
    K = np.array([[fx, 0, cx], [0, fx, cy], [0, 0, 1.]]); dist = np.array([k, 0, 0, 0.])
    gt = {}
    for im in r.images.values():
        if not im.name.startswith('w_'): continue
        cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
        R = cw.rotation.matrix(); gt[int(im.name[2:6])] = T(-R.T @ np.array(cw.translation))[0]
    def gt_q(qi):
        tq = (qi - 1) + 0.25; i0 = int(tq / 0.5) + 1
        return (gt[i0] + gt[i0 + 1]) / 2 if i0 in gt and i0 + 1 in gt else None
    mk = np.array(json.load(open(os.path.join(a.karte[0].split('=', 1)[1], 'map_meta.json')))['marker']) if os.path.exists(os.path.join(a.karte[0].split('=', 1)[1], 'map_meta.json')) else np.array([0, 1.537, 0])
    sets = {'q': ([(int(f[-7:-4]), f) for f in sorted(glob.glob(os.path.join(W, 'q', 'q_*.jpg')))], gt_q),
            'm': ([(int(os.path.basename(f)[:3]), f) for f in sorted(glob.glob(os.path.join(W, 'qd', '*.jpg')))], lambda qi: mk)}
    orb = cv2.ORB_create(1000); bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    print('| Karte | Merkmale | Modus | Bilder | Bild | geortet | Paare | Inlier | Median m | p90 m | max m | ms/Bild |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|')
    for spec in a.karte:
        name, d = spec.split('=', 1)
        D = np.fromfile(os.path.join(d, 'map_desc.bin'), np.uint8).reshape(-1, 32)
        X = np.fromfile(os.path.join(d, 'map_xyz.bin'), '<f4').reshape(-1, 3).astype(np.float64)
        for mode in a.modus:
            for s in a.set:
                files, gtf = sets[s]
                for deg in ([False] if a.nur_klar else [False, True]):
                    rng = np.random.default_rng(1); ok = 0; errs = []; inl = []; prs = []; t0 = time.time()
                    for qi, fn in files:
                        img = cv2.imread(fn, 0)
                        if deg: img = degrade(img, rng)
                        kp, de = orb.detectAndCompute(img, None)
                        if de is None: continue
                        mm = match(bf, de, D, X, mode); prs.append(len(mm))
                        if len(mm) < 15: continue
                        obj = X[[j for _, j in mm]]; ip = np.array([kp[i].pt for i, _ in mm])
                        good, rv, tv, il = cv2.solvePnPRansac(obj, ip, K, dist, iterationsCount=400, reprojectionError=4.0, flags=cv2.SOLVEPNP_EPNP)
                        if not good or il is None or len(il) < 25: continue
                        good, rv, tv = cv2.solvePnP(obj[il[:, 0]], ip[il[:, 0]], K, dist, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
                        R, _ = cv2.Rodrigues(rv); c = (-R.T @ tv).ravel()
                        if not (0.3 < c[1] < 3.2): continue
                        ok += 1; inl.append(len(il)); g = gtf(qi)
                        if g is not None: errs.append(np.linalg.norm(c - g))
                    e = np.array(errs); f3 = lambda v: f'{v:.2f}' if len(e) else '–'
                    print(f"| {name} | {len(D)} | {mode} | {'Rundgang' if s == 'q' else 'Markierung'} | {'gestört' if deg else 'klar'} | {ok}/{len(files)} | "
                          f"{int(np.median(prs)) if prs else 0} | {int(np.median(inl)) if inl else 0} | {f3(np.median(e) if len(e) else 0)} | "
                          f"{f3(np.percentile(e, 90) if len(e) else 0)} | {f3(e.max() if len(e) else 0)} | {round((time.time() - t0) / len(files) * 1000)} |", flush=True)

if __name__ == '__main__':
    main()

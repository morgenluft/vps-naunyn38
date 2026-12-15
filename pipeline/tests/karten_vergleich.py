"""Vergleicht Karten (Server-Format map_desc.bin/map_xyz.bin) auf denselben Testbildern – gemeinsamer Maßstab für alle Modelle.

Ortet die 122 zurückgehaltenen Rundgang-Testbilder (q/, mit Sollposition aus dem COLMAP-Modell) und/oder die 73
Markierungsbilder (qd/, Soll = Markierung) – jeweils klar und künstlich gestört (Unschärfe, wenig Kontrast, Rauschen
als Ersatz für Schnee/Dämmerung). Abgleich wie im Browser: ORB 1000, Ratio-Test klassisch (3.3) oder räumlich (3.4),
PnP-RANSAC EPNP 4 px, Annahme ab 25 Inliern und Höhe 0,3–3,2 m.

  python pipeline/arbeitsordner_anlegen.py --work arbeit
  python pipeline/tests/karten_vergleich.py --arbeit arbeit/karte \
      --karte bisher=daten/server_vps-daten --karte neu=out_vps-daten --modus raeumlich --set q m

Ausgabe je Karte/Modus/Bildsatz: geortet, Median Paare/Inlier, Fehler Median/p90/max (m), ms pro Bild.

Vorwissen (ab v3.6, --vorwissen): wie im Browser bei bekannter Position nur einen Teil der Karte prüfen.
  ohne      ganze Karte (Standard, wie bisher)
  kegel80   Sichtkegel um die vorhergesagte Blickrichtung, 0,5–80 m (Browser bis v3.5)
  kegel40   dito, 0,5–40 m
  sicht80   zusätzlich nur Merkmale von Kameras im Umkreis --sicht-radius (6 m) mit Blickrichtung innerhalb
            --sicht-winkel (60°) – braucht map_src.bin und meta.cams; zu wenige Kandidaten -> kegel80
  sicht40   dito mit Sichtkegel bis 40 m
  Vorwissen wird simuliert: Rundgang = Sollpose (Nachbarbilder) mit 1 m seitlichem Versatz und 5° Drehfehler
  (fester Zufall); Markierung = Lage aus dem Abgleich des klaren Bildes ohne Vorwissen, 1 m / 5° versetzt.
  Bilder ohne Vorwissen (Markierung nicht geortet) werden mit der ganzen Karte abgeglichen.
--breite 540: Abfragebild wie im Browser auf diese Breite verkleinert (Standard 720 = Originalbreite).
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

def match(bf, de, D, X, mode, idx=None):
    # idx: Teilmenge der Karte (Vorwissen); Rückgabe immer mit Indizes der ganzen Karte
    Ds = D if idx is None else D[idx]
    g = (lambda j: j) if idx is None else (lambda j: int(idx[j]))
    if mode == 'klassisch':
        return [(a.queryIdx, g(a.trainIdx)) for a, b in (m for m in bf.knnMatch(de, Ds, k=2) if len(m) == 2) if a.distance < 0.8 * b.distance]
    out = []
    for mv in bf.knnMatch(de, Ds, k=6):
        if len(mv) < 2: continue
        a = mv[0]
        if a.distance > 64: continue
        ja = g(a.trainIdx)
        b = next((c for c in mv[1:] if np.sum((X[g(c.trainIdx)] - X[ja])**2) > 0.0625), None)
        if b is not None and not (a.distance < 0.8 * b.distance): continue
        out.append((a.queryIdx, ja))
    return out

MIN_SUB = 300  # wie im Browser: weniger Kandidaten -> nächstgrößere Auswahl

def kegel(X, c, fw, half, dmax):
    V = X - c; d = np.linalg.norm(V, axis=1)
    return np.nonzero((d >= 0.5) & (d <= dmax) & ((V @ fw) / np.maximum(d, 1e-9) > np.cos(half)))[0]

def teilmenge(art, X, vis, c, fw, half, radius, winkel):
    """Wie subset() im Browser-Worker. vis = (src, cams) oder None."""
    if art == 'ohne' or c is None: return None
    k80 = kegel(X, c, fw, half, 80.0)
    fallback = k80 if len(k80) > MIN_SUB else None
    if art == 'kegel80': return fallback
    dmax = 40.0 if art.endswith('40') else 80.0
    k = k80 if dmax == 80.0 else k80[np.linalg.norm(X[k80] - c, axis=1) <= dmax]
    if art.startswith('sicht'):
        src, cams, pano, mk = vis
        ok = (np.linalg.norm(cams[:, :3] - c, axis=1) <= radius) & (cams[:, 3:] @ fw >= np.cos(np.radians(winkel)))
        okp = np.linalg.norm(mk - c) <= radius  # Panorama-Merkmale: gesehen von der Markierung, jede Richtung
        sel = np.zeros(len(src), bool); s = src[k]
        sel[k] = np.where(s == pano, okp, ok[np.minimum(s, len(cams) - 1)])
        k = np.nonzero(sel)[0]
    return k if len(k) > MIN_SUB else fallback

def drehe(fw, rng, grad):
    a = rng.normal(size=3); a -= (a @ fw) * fw; a /= np.linalg.norm(a)
    t = np.radians(grad); v = np.cos(t) * fw + np.sin(t) * a; return v / np.linalg.norm(v)

def versetze(c, rng, m):
    w = rng.uniform(0, 2 * np.pi); return c + m * np.array([np.cos(w), 0, np.sin(w)])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--arbeit', required=True, help='Arbeitsordner karte/ (q/, qd/, sparse3/0, frame.json)')
    ap.add_argument('--karte', action='append', required=True, help='NAME=ORDNER mit map_desc.bin und map_xyz.bin (mehrfach)')
    ap.add_argument('--modus', nargs='+', default=['raeumlich'], choices=['klassisch', 'raeumlich'])
    ap.add_argument('--set', nargs='+', default=['q', 'm'], choices=['q', 'm'], help='q = Rundgang-Testbilder, m = Markierung')
    ap.add_argument('--nur-klar', action='store_true')
    ap.add_argument('--vorwissen', nargs='+', default=['ohne'], choices=['ohne', 'kegel80', 'kegel40', 'sicht80', 'sicht40'])
    ap.add_argument('--sicht-radius', type=float, default=6.0); ap.add_argument('--sicht-winkel', type=float, default=60.0)
    ap.add_argument('--breite', nargs='+', type=int, default=[720])
    a = ap.parse_args()
    W = a.arbeit
    fr = json.load(open(os.path.join(W, 'frame.json'))); T, Mw = to_local_fn(fr); fwd = {}
    r = pycolmap.Reconstruction(os.path.join(W, 'sparse3', '0')); fx, cx, cy, k = list(r.cameras.values())[0].params
    K = np.array([[fx, 0, cx], [0, fx, cy], [0, 0, 1.]]); dist = np.array([k, 0, 0, 0.])
    gt = {}
    for im in r.images.values():
        if not im.name.startswith('w_'): continue
        cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
        R = cw.rotation.matrix(); gt[int(im.name[2:6])] = T(-R.T @ np.array(cw.translation))[0]
        fwd[int(im.name[2:6])] = Mw @ R[2]
    def gt_q(qi):
        tq = (qi - 1) + 0.25; i0 = int(tq / 0.5) + 1
        return (gt[i0] + gt[i0 + 1]) / 2 if i0 in gt and i0 + 1 in gt else None
    def fw_q(qi):
        tq = (qi - 1) + 0.25; i0 = int(tq / 0.5) + 1
        if i0 not in fwd or i0 + 1 not in fwd: return None
        v = fwd[i0] + fwd[i0 + 1]; return v / np.linalg.norm(v)
    mk = np.array(json.load(open(os.path.join(a.karte[0].split('=', 1)[1], 'map_meta.json')))['marker']) if os.path.exists(os.path.join(a.karte[0].split('=', 1)[1], 'map_meta.json')) else np.array([0, 1.537, 0])
    sets = {'q': ([(int(f[-7:-4]), f) for f in sorted(glob.glob(os.path.join(W, 'q', 'q_*.jpg')))], gt_q),
            'm': ([(int(os.path.basename(f)[:3]), f) for f in sorted(glob.glob(os.path.join(W, 'qd', '*.jpg')))], lambda qi: mk)}
    orb = cv2.ORB_create(1000); bf = cv2.BFMatcher(cv2.NORM_HAMMING)

    def orte(img, D, X, mode, idx, Kb):
        kp, de = orb.detectAndCompute(img, None)
        if de is None: return 0, None
        mm = match(bf, de, D, X, mode, idx)
        if len(mm) < 15: return len(mm), None
        obj = X[[j for _, j in mm]]; ip = np.array([kp[i].pt for i, _ in mm])
        good, rv, tv, il = cv2.solvePnPRansac(obj, ip, Kb, dist, iterationsCount=400, reprojectionError=4.0, flags=cv2.SOLVEPNP_EPNP)
        if not good or il is None or len(il) < 25: return len(mm), None
        good, rv, tv = cv2.solvePnP(obj[il[:, 0]], ip[il[:, 0]], Kb, dist, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
        R, _ = cv2.Rodrigues(rv); c = (-R.T @ tv).ravel()
        if not (0.3 < c[1] < 3.2): return len(mm), None
        return len(mm), (c, R[2], len(il))

    zeige_vw = a.vorwissen != ['ohne'] or a.breite != [720]
    print('| Karte | Merkmale | Modus | ' + ('Vorwissen | Breite | Kandidaten | ' if zeige_vw else '') + 'Bilder | Bild | geortet | Paare | Inlier | Median m | p90 m | max m | ms/Bild |')
    print('|---|---|---|' + ('---|---|---|' if zeige_vw else '') + '---|---|---|---|---|---|---|---|---|')
    for spec in a.karte:
        name, d = spec.split('=', 1)
        D = np.fromfile(os.path.join(d, 'map_desc.bin'), np.uint8).reshape(-1, 32)
        X = np.fromfile(os.path.join(d, 'map_xyz.bin'), '<f4').reshape(-1, 3).astype(np.float64)
        vis = None
        if any(v.startswith('sicht') for v in a.vorwissen):
            meta = json.load(open(os.path.join(d, 'map_meta.json'), encoding='utf-8'))
            src = np.fromfile(os.path.join(d, 'map_src.bin'), '<u2').astype(np.int64)
            vis = (src, np.array(meta['cams'], float), meta.get('src_pano', 65535), np.array(meta['marker'], float))
        # Vorwissen je Bild (fester Zufall, für alle Varianten gleich)
        prio = {}
        if a.vorwissen != ['ohne']:
            rp = np.random.default_rng(7)
            for s in a.set:
                for qi, fn in sets[s][0]:
                    if s == 'q':
                        c0, f0 = gt_q(qi), fw_q(qi)
                    else:
                        _, res = orte(cv2.imread(fn, 0), D, X, mode='raeumlich', idx=None, Kb=K)
                        c0, f0 = (mk, res[1]) if res else (None, None)
                    prio[(s, qi)] = (versetze(c0, rp, 1.0), drehe(f0, rp, 5.0)) if c0 is not None and f0 is not None else (None, None)
        for mode in a.modus:
          for vw in a.vorwissen:
            for bw in a.breite:
              sc = bw / 720.0; Kb = K.copy(); Kb[:2] *= sc
              for s in a.set:
                files, gtf = sets[s]
                for deg in ([False] if a.nur_klar else [False, True]):
                    rng = np.random.default_rng(1); ok = 0; errs = []; inl = []; prs = []; subs = []; t0 = time.time()
                    for qi, fn in files:
                        img = cv2.imread(fn, 0)
                        if deg: img = degrade(img, rng)
                        if bw != img.shape[1]: img = cv2.resize(img, (bw, round(img.shape[0] * bw / img.shape[1])), interpolation=cv2.INTER_AREA)
                        c0, f0 = prio.get((s, qi), (None, None))
                        half = np.arctan(np.hypot(0.5, 0.5 * img.shape[0] / img.shape[1]) / (Kb[0, 0] / img.shape[1])) + np.radians(10)
                        idx = teilmenge(vw, X, vis, c0, f0, half, a.sicht_radius, a.sicht_winkel)
                        subs.append(len(D) if idx is None else len(idx))
                        n, res = orte(img, D, X, mode, idx, Kb); prs.append(n)
                        if res is None: continue
                        c = res[0]; ok += 1; inl.append(res[2]); g = gtf(qi)
                        if g is not None: errs.append(np.linalg.norm(c - g))
                    e = np.array(errs); f3 = lambda v: f'{v:.2f}' if len(e) else '–'
                    print(f"| {name} | {len(D)} | {mode} | " + (f"{vw} | {bw} | {int(np.median(subs))} | " if zeige_vw else '') +
                          f"{'Rundgang' if s == 'q' else 'Markierung'} | {'gestört' if deg else 'klar'} | {ok}/{len(files)} | "
                          f"{int(np.median(prs)) if prs else 0} | {int(np.median(inl)) if inl else 0} | {f3(np.median(e) if len(e) else 0)} | "
                          f"{f3(np.percentile(e, 90) if len(e) else 0)} | {f3(e.max() if len(e) else 0)} | {round((time.time() - t0) / len(files) * 1000)} |", flush=True)

if __name__ == '__main__':
    main()

"""Prüft (Python, ohne Browser), ob sich die Brennweite über den kleinsten Rückprojektionsfehler finden lässt.
Startet mit falschem Wert (fn0) und schätzt auf Rundgang-/Referenzbildern; Sollwert f/Breite = 1101,98/720 = 1,529.
  python pipeline/tests/test_bildwinkel_schaetzung.py --karte daten/karte --bilder daten/bilder/rundgang_2fps
"""
import argparse, glob, os, numpy as np, cv2

def run(path, fn0, D, X, orb, bf):
    g = cv2.imread(path, 0); H, W = g.shape
    kp, de = orb.detectAndCompute(g, None)
    if de is None: return None
    o, im = [], []
    for m in bf.knnMatch(de, D, k=2):
        if len(m) == 2 and m[0].distance < 0.8 * m[1].distance: o.append(X[m[0].trainIdx]); im.append(kp[m[0].queryIdx].pt)
    if len(o) < 15: return None
    o, im = np.array(o), np.array(im)
    K = lambda f: np.array([[f*W, 0, W/2], [0, f*W, H/2], [0, 0, 1.]])
    ok, rv, tv, inl = cv2.solvePnPRansac(o, im, K(fn0), None, iterationsCount=400, reprojectionError=4, flags=cv2.SOLVEPNP_EPNP)
    if not ok or inl is None or len(inl) < 25: return None
    O, I = o[inl[:, 0]], im[inl[:, 0]]; res = []
    for s in np.arange(0.85, 1.151, 0.01):
        f = fn0 * s; ok, r2, t2 = cv2.solvePnP(O, I, K(f), None, rv.copy(), tv.copy(), True, cv2.SOLVEPNP_ITERATIVE)
        p, _ = cv2.projectPoints(O, r2, t2, K(f), None); e = np.linalg.norm(p[:, 0] - I, axis=1)
        res.append((np.mean(np.minimum(e, 4)**2), f))
    return min(res)[1]

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--karte', required=True); ap.add_argument('--bilder', required=True)
    ap.add_argument('--start', type=float, nargs='*', default=[1.40, 1.53, 1.65]); a = ap.parse_args()
    D = np.load(os.path.join(a.karte, 'db5_desc.npy')); X = np.load(os.path.join(a.karte, 'db5_xyz.npy')).astype(np.float64)
    orb = cv2.ORB_create(1000); bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    fr = sorted(glob.glob(os.path.join(a.bilder, 'w_*.jpg')))[5::12] + sorted(glob.glob(os.path.join(a.bilder, 'r_*.jpg')))[::6]
    for fn0 in a.start:
        v = np.array([e for e in (run(p, fn0, D, X, orb, bf) for p in fr) if e])
        print(f'Start {fn0}: {len(v)} Bilder, Median {np.median(v):.3f}, p10/p90 {np.percentile(v, [10, 90]).round(3)} (Soll 1,529)')

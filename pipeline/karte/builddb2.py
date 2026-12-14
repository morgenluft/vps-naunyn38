import argparse, json, os, sys
import cv2, numpy as np, pycolmap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from map_filter import dedup_features, in_bounds


def main():
    ap = argparse.ArgumentParser(description='Trianguliert Rundgang-ORB-Merkmale und bereinigt Ausreißer/Ballungen.')
    ap.add_argument('--ymin', type=float, default=-0.15)
    ap.add_argument('--ymax', type=float, default=25.0)
    ap.add_argument('--rmax', type=float, default=70.0)
    ap.add_argument('--cell', type=float, default=0.0, help='Voxel für Deduplizierung; 0 = aus (Standard, Messung 14.12.: kostet Treffer bei schlechten Bildern)')
    ap.add_argument('--max-per-cell', type=int, default=6)
    ap.add_argument('--ham-thresh', type=int, default=24)
    args = ap.parse_args()

    r = pycolmap.Reconstruction('sparse3/0'); f = json.load(open('frame.json'))
    s = f['scale']; up = np.array(f['up']); g = f['ground']; rc = np.array(f['ref_center'])
    e1 = np.cross(up, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(up, e1); o = rc - ((rc @ up) - g) * up
    Mw = np.stack([e1, up, -e2])
    def T(X): return ((np.atleast_2d(X) - o) @ Mw.T) * s
    cam = list(r.cameras.values())[0]; fx, cx, cy, k = cam.params
    K = np.array([[fx, 0, cx], [0, fx, cy], [0, 0, 1.]]); dist = np.array([k, 0, 0, 0.])
    ims = {}
    for im in r.images.values():
        if not im.name.startswith('w_'): continue
        cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
        ims[int(im.name[2:6])] = (im.name, cw.rotation.matrix(), np.array(cw.translation))
    orb = cv2.ORB_create(nfeatures=1500, scaleFactor=1.2, nlevels=8)
    feat = {}
    for i, (n, R, t) in ims.items():
        img = cv2.imread('img2/' + n, 0); kp, de = orb.detectAndCompute(img, None)
        pts = np.array([q.pt for q in kp]); und = cv2.undistortPoints(pts.reshape(-1, 1, 2), K, dist).reshape(-1, 2)
        feat[i] = (kp, de, und)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    D, X, SRC, ANG = [], [], [], []
    keys = sorted(ims)
    for i in keys:
        kpi, dei, ui = feat[i]; Ri, ti = ims[i][1], ims[i][2]; Pi = np.hstack([Ri, ti[:, None]]); ci = -Ri.T @ ti
        best = {}
        for dj in (-6, -4, -2, 2, 4, 6):
            j = i + dj
            if j not in ims: continue
            kpj, dej, uj = feat[j]; Rj, tj = ims[j][1], ims[j][2]; Pj = np.hstack([Rj, tj[:, None]]); cj = -Rj.T @ tj
            if np.linalg.norm(ci - cj) * s < 0.4: continue
            m = bf.knnMatch(dei, dej, k=2); good = [a for a, b in m if a.distance < 0.75 * b.distance]
            if len(good) < 10: continue
            a = np.array([ui[q.queryIdx] for q in good]); b = np.array([uj[q.trainIdx] for q in good])
            Xh = cv2.triangulatePoints(Pi, Pj, a.T, b.T); Xw = (Xh[:3] / Xh[3]).T
            for q, xw, pa, pb in zip(good, Xw, a, b):
                xi = Ri @ xw + ti; xj = Rj @ xw + tj
                if xi[2] <= 0 or xj[2] <= 0: continue
                ei = np.linalg.norm(xi[:2] / xi[2] - pa) * fx; ej = np.linalg.norm(xj[:2] / xj[2] - pb) * fx
                if ei > 1.5 or ej > 1.5: continue
                v1 = xw - ci; v2 = xw - cj; ang = np.degrees(np.arccos(np.clip(v1 @ v2 / np.linalg.norm(v1) / np.linalg.norm(v2), -1, 1)))
                if ang < 2.0: continue
                d = np.linalg.norm(v1) * s
                if d > 70: continue
                # bestes (groesster Winkel) je Merkmal
                if q.queryIdx not in best or ang > best[q.queryIdx][1]: best[q.queryIdx] = (xw, ang)
        for qi, (xw, ang) in best.items():
            D.append(dei[qi]); X.append(T(xw)[0]); SRC.append(i); ANG.append(ang)

    D = np.array(D, np.uint8); X = np.array(X, np.float32)
    SRC = np.array(SRC, np.int32); ANG = np.array(ANG, np.float32)
    n_raw = len(D)
    m = in_bounds(X, ymin=args.ymin, ymax=args.ymax, rmax=args.rmax)
    D, X, SRC, ANG = D[m], X[m], SRC[m], ANG[m]
    # Geometrisch stabilere Punkte (größerer Triangulationswinkel) beim Deduplizieren bevorzugen
    order = None
    D, X, SRC = dedup_features(D, X, SRC, cell=args.cell, max_per_cell=args.max_per_cell,
                               ham_thresh=args.ham_thresh, order=order)
    np.save('db2_desc.npy', D); np.save('db2_xyz.npy', X); np.save('db2_src.npy', SRC)
    print(f'db2 roh {n_raw} -> gefiltert {len(D)} ({len(D) / len(keys):.1f} pro Bild)')


if __name__ == '__main__':
    main()

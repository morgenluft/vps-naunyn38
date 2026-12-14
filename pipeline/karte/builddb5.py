import argparse, json, os, sys
import numpy as np, pycolmap
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from map_filter import dedup_features, in_bounds


def main():
    ap = argparse.ArgumentParser(description='Ordnet Panorama-ORB-Merkmalen 3D-Tiefen zu und baut db5.')
    ap.add_argument('--ymin', type=float, default=-0.15)
    ap.add_argument('--ymax', type=float, default=25.0)
    ap.add_argument('--rmax', type=float, default=70.0)
    ap.add_argument('--min-grp', type=int, default=2)
    ap.add_argument('--max-dg', type=float, default=25.0)
    ap.add_argument('--no-ground', action='store_true')
    ap.add_argument('--cell', type=float, default=0.0, help='0 = keine Deduplizierung (Standard)')
    ap.add_argument('--max-per-cell', type=int, default=6)
    ap.add_argument('--gnd-cell', type=float, default=0.0, help='0 = keine Deduplizierung (Standard)')
    ap.add_argument('--gnd-max-per-cell', type=int, default=3)
    ap.add_argument('--ham-thresh', type=int, default=24)
    args = ap.parse_args()

    r = pycolmap.Reconstruction('sparse3/0'); f = json.load(open('frame.json'))
    s = f['scale']; up = np.array(f['up']); g = f['ground']; rc = np.array(f['ref_center'])
    e1 = np.cross(up, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(up, e1); o = rc - ((rc @ up) - g) * up
    Mw = np.stack([e1, up, -e2])
    def T(X): return ((np.atleast_2d(X) - o) @ Mw.T) * s
    A = np.load('A_pano2local.npy'); mc = np.load('marker_local.npy')

    D2 = np.load('db2_desc.npy'); X2 = np.load('db2_xyz.npy')
    m2 = in_bounds(X2, ymin=args.ymin, ymax=args.ymax, rmax=args.rmax)
    D2, X2 = D2[m2], X2[m2]

    Pcol = np.array([T(p.xyz)[0] for p in r.points3D.values() if p.error < 2 and p.track.length() >= 3])
    Pcol = Pcol[in_bounds(Pcol, ymin=args.ymin, ymax=args.ymax, rmax=args.rmax)]
    P = np.vstack([Pcol, X2])
    v = P - mc; dist = np.linalg.norm(v, axis=1); u = v / np.maximum(dist[:, None], 1e-9)
    tree = cKDTree(u)

    rd = np.fromfile('ref_desc.bin', np.uint8).reshape(-1, 32)
    rr = np.fromfile('ref_rays.bin', np.float32).reshape(-1, 3)
    rl = (A @ rr.T).T
    th = np.radians(0.8)
    keep, X, kg, Xg = [], [], [], []
    for i, ray in enumerate(rl):
        idx = tree.query_ball_point(ray, 2 * np.sin(th / 2))
        dg = mc[1] / (-ray[1]) if ray[1] < -0.05 else np.inf     # Schnitt mit dem Boden
        dm = None
        if len(idx) >= args.min_grp:
            d = np.sort(dist[idx]); grp = d[d <= d[0] * 1.12]
            if len(grp) >= args.min_grp:
                dm = float(np.median(grp))
        if dm is not None and dm < dg * 0.92:
            pt = mc + ray * dm
            if in_bounds(pt, ymin=args.ymin, ymax=args.ymax, rmax=args.rmax)[0]:
                keep.append(i); X.append(pt)
        elif not args.no_ground and args.ymin <= 0.0 and dg <= args.max_dg:
            kg.append(i); Xg.append(mc + ray * dg)
        elif dm is not None:
            pt = mc + ray * dm
            if in_bounds(pt, ymin=args.ymin, ymax=args.ymax, rmax=args.rmax)[0]:
                keep.append(i); X.append(pt)

    Xp = np.array(X, np.float32) if X else np.zeros((0, 3), np.float32)
    Dp = rd[keep] if keep else np.zeros((0, 32), np.uint8)
    Dp, Xp = dedup_features(Dp, Xp, cell=args.cell, max_per_cell=args.max_per_cell, ham_thresh=args.ham_thresh)

    if kg:
        Xga = np.array(Xg, np.float32)
        Dga = rd[kg]
        Dga, Xga = dedup_features(Dga, Xga, cell=args.gnd_cell, max_per_cell=args.gnd_max_per_cell, ham_thresh=args.ham_thresh)
        Dp = np.vstack([Dp, Dga]); Xp = np.vstack([Xp, Xga])
        ng = len(Xga)
    else:
        ng = 0

    print('davon Boden', ng)
    if len(Xp):
        print('Panorama-Merkmale mit Tiefe', len(Xp), 'von', len(rd),
              '| Entfernung median %.1f m' % np.median(np.linalg.norm(Xp - mc, axis=1)))
    D = np.vstack([D2, Dp]); XX = np.vstack([X2, Xp])
    np.save('db5_desc.npy', D); np.save('db5_xyz.npy', XX); print('db5', len(D))


if __name__ == '__main__':
    main()

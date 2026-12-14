import argparse, json, sys, time
import cv2, numpy as np, pycolmap


def match_pairs(bf, de, D, X, spatial=False, k_nn=6, min_sep=0.25, max_ham=64):
    if de is None or len(de) == 0:
        return []
    if not spatial:
        m = bf.knnMatch(de, D, k=2)
        return [a for a, b in m if a.distance < 0.8 * b.distance]
    matches = bf.knnMatch(de, D, k=k_nn)
    good = []
    for mv in matches:
        if len(mv) < 2:
            continue
        a = mv[0]
        if a.distance > max_ham:
            continue
        xa = X[a.trainIdx]
        b = None
        for cand in mv[1:]:
            if np.linalg.norm(X[cand.trainIdx] - xa) >= min_sep:
                b = cand
                break
        if b is not None and a.distance < 0.8 * b.distance:
            good.append(a)
    return good


def main():
    ap = argparse.ArgumentParser(description='Testet 122 Rundgang-Bilder gegen db2 oder db5.')
    ap.add_argument('maxper', nargs='?', type=int, default=99)
    ap.add_argument('--db5', action='store_true', help='db5_desc.npy / db5_xyz.npy statt db2 laden')
    ap.add_argument('--desc', help='Pfad zur Deskriptor-.npy-Datei')
    ap.add_argument('--xyz', help='Pfad zur 3D-Punkte-.npy-Datei')
    ap.add_argument('--spatial', action='store_true', help='räumlich entkoppelten Ratio-Test (wie v3.4) verwenden')
    ap.add_argument('--k-nn', type=int, default=6)
    ap.add_argument('--min-sep', type=float, default=0.25)
    ap.add_argument('--max-ham', type=int, default=64)
    args = ap.parse_args()

    desc_path = args.desc or ('db5_desc.npy' if args.db5 else 'db2_desc.npy')
    xyz_path = args.xyz or ('db5_xyz.npy' if args.db5 else 'db2_xyz.npy')

    r = pycolmap.Reconstruction('sparse3/0'); f = json.load(open('frame.json'))
    s = f['scale']; up = np.array(f['up']); g = f['ground']; rc = np.array(f['ref_center'])
    e1 = np.cross(up, [0, 0, 1.0]); e1 /= np.linalg.norm(e1); e2 = np.cross(up, e1); o = rc - ((rc @ up) - g) * up
    Mw = np.stack([e1, up, -e2])
    def T(X): return ((np.atleast_2d(X) - o) @ Mw.T) * s
    D = np.load(desc_path); X = np.load(xyz_path)
    if args.maxper < 99 and not args.db5 and not args.desc:
        P = np.load('db2_src.npy')
        keep = []; cnt = {}
        for i, p in enumerate(P):
            if cnt.get(p, 0) < args.maxper: keep.append(i); cnt[p] = cnt.get(p, 0) + 1
        D = D[keep]; X = X[keep]
    print('db', len(D), f'({desc_path})', 'spatial' if args.spatial else 'k=2')
    cam = list(r.cameras.values())[0]; fx, cx, cy, k = cam.params
    K = np.array([[fx, 0, cx], [0, fx, cy], [0, 0, 1.]]); dist = np.array([k, 0, 0, 0.])
    # ground truth camera centers by time (map frames w_i at 2fps)
    gt = {}
    for im in r.images.values():
        if not im.name.startswith('w_'): continue
        cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
        R = cw.rotation.matrix(); c = -R.T @ cw.translation; i = int(im.name[2:6]); gt[i] = T(c)[0]
    orb = cv2.ORB_create(nfeatures=1500, scaleFactor=1.2, nlevels=8)
    bf = cv2.BFMatcher(cv2.NORM_HAMMING)
    res = []; t0 = time.time()
    for qi in range(1, 123):
        img = cv2.imread(f'q/q_{qi:03d}.jpg', 0); kp, de = orb.detectAndCompute(img, None)
        good = match_pairs(bf, de, D, X, args.spatial, args.k_nn, args.min_sep, args.max_ham)
        if len(good) < 12: res.append((qi, len(good), 0, np.nan)); continue
        obj = X[[g.trainIdx for g in good]].astype(np.float64); img_pts = np.array([kp[g.queryIdx].pt for g in good])
        ok, rv, tv, inl = cv2.solvePnPRansac(obj, img_pts, K, dist, iterationsCount=500, reprojectionError=4.0, flags=cv2.SOLVEPNP_EPNP)
        if not ok or inl is None or len(inl) < 12: res.append((qi, len(good), 0 if inl is None else len(inl), np.nan)); continue
        ok, rv, tv = cv2.solvePnP(obj[inl[:, 0]], img_pts[inl[:, 0]], K, dist, rv, tv, True, cv2.SOLVEPNP_ITERATIVE)
        R, _ = cv2.Rodrigues(rv); c = (-R.T @ tv).ravel()
        # query at t=qi-1+0.25 (1fps from 0.25) -> map frame index i with time (i-1)*0.5 ~ ; nearest two
        tq = (qi - 1) + 0.25; i0 = int(tq / 0.5) + 1
        if i0 in gt and i0 + 1 in gt: ref = (gt[i0] + gt[i0 + 1]) / 2; err = np.linalg.norm(c - ref)
        else: err = -1
        res.append((qi, len(good), len(inl), err))
    a = np.array(res, float); e = a[:, 3].copy(); nogt = (e == -1); e[nogt] = np.nan
    print('ortet', int(np.sum(a[:, 2] >= 12)), 'von', len(a), '| ohne Vergleichswert', int(nogt.sum()))
    print('nicht geortet:', [(int(x[0]), int(x[1]), int(x[2])) for x in a if x[2] < 12])
    print('found', int(np.sum(~np.isnan(e))), 'of', len(a), '| pos err median %.2f m p90 %.2f max %.2f' % (np.nanmedian(e), np.nanpercentile(e, 90), np.nanmax(e)), '| inliers median', np.median(a[:, 2]), '| %.0f ms/query' % ((time.time() - t0) / len(a) * 1000))


if __name__ == '__main__':
    main()

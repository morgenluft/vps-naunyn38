import cv2, numpy as np, json, glob, sys, time
from scipy.spatial.transform import Rotation as Rot, Slerp
kind = sys.argv[1] if len(sys.argv) > 1 else 'sift'
d = json.load(open('cams.json')); p = json.load(open('pose.json'))
Rs = [np.array(R) for R in p['Rs']]
f = d['cams'][0]['f']; k1 = d['cams'][0]['k1']; cx = d['cams'][0]['ppx']; cy = d['cams'][0]['ppy']
def rays(pts):
    x = (pts[:, 0] - cx) / f; y = (pts[:, 1] - cy) / f
    s = 1 + k1 * (x * x + y * y)
    v = np.stack([x * s, y * s, np.ones_like(x)], 1)
    return v / np.linalg.norm(v, axis=1, keepdims=True)
if kind == 'sift':
    det = cv2.SIFT_create(nfeatures=1500); norm = cv2.NORM_L2
else:
    det = cv2.ORB_create(nfeatures=1500); norm = cv2.NORM_HAMMING
dbd, dbr = [], []
for fn, R in zip(d['files'], Rs):
    im = cv2.imread(fn, 0)
    kp, de = det.detectAndCompute(im, None)
    pts = np.array([k.pt for k in kp])
    dbd.append(de); dbr.append(rays(pts) @ R.T)
dbd = np.vstack(dbd); dbr = np.vstack(dbr)
bf = cv2.BFMatcher(norm)
print('db features', len(dbd))
def kabsch(a, b):  # find R with R a ~ b
    H = a.T @ b; U, S, Vt = np.linalg.svd(H)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))])
    return Vt.T @ D @ U.T
rng = np.random.default_rng(0)
key = Rot.from_matrix(np.array(Rs)); slerp = Slerp(np.arange(len(Rs)), key)
errs = []; times = []
qs = sorted(glob.glob('q/*.jpg'))
for qi, fn in enumerate(qs):
    if qi + 1 >= len(Rs): break
    t0 = time.time()
    im = cv2.imread(fn, 0)
    kp, de = det.detectAndCompute(im, None)
    m = bf.knnMatch(de, dbd, k=2)
    good = [a for a, b in m if a.distance < 0.8 * b.distance]
    if len(good) < 10: errs.append(np.nan); print(qi, 'too few'); continue
    a = rays(np.array([kp[g.queryIdx].pt for g in good])); b = dbr[[g.trainIdx for g in good]]
    best = None; th = np.cos(np.radians(0.5))
    for _ in range(300):
        i = rng.choice(len(good), 2, replace=False)
        R = kabsch(a[i], b[i])
        inl = np.sum((a @ R.T) * b, 1) > th
        if best is None or inl.sum() > best.sum(): best = inl
    R = kabsch(a[best], b[best])
    times.append(time.time() - t0)
    gt = slerp(qi + 0.5).as_matrix()
    err = np.degrees((Rot.from_matrix(R) * Rot.from_matrix(gt).inv()).magnitude())
    fw = R @ [0, 0, 1]
    errs.append(err)
    print(f'q{qi+1:02d} matches {len(good):4d} inliers {best.sum():4d}  yaw {np.degrees(np.arctan2(fw[0], fw[2])):7.1f}  err {err:5.2f} deg')
e = np.array(errs)
print(kind, 'median err', np.nanmedian(e), '90%', np.nanpercentile(e, 90), 'max', np.nanmax(e), 'fail>5deg', np.sum((e > 5) | np.isnan(e)), 'of', len(e), 'ms/query', 1000 * np.mean(times))

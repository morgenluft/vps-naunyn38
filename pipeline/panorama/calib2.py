import cv2, numpy as np, glob, json, time
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as Rot
from scipy.sparse import lil_matrix
cv2.setNumThreads(2)
files = sorted(glob.glob('g/*.jpg'))
imgs = [cv2.imread(f) for f in files]
h, w = imgs[0].shape[:2]
t = time.time()
finder = cv2.SIFT_create(nfeatures=1500)
feats = [cv2.detail.computeImageFeatures2(finder, im) for im in imgs]
for i, f in enumerate(feats): f.img_idx = i
matcher = cv2.detail_BestOf2NearestMatcher(False, 0.3)
pm = matcher.apply2(feats)
print('match', time.time() - t, flush=True)
# collect inlier correspondences
pairs = []
for m in pm:
    i, j = m.src_img_idx, m.dst_img_idx
    if i < 0 or j < 0 or i >= j or m.confidence < 1.0: continue
    mask = np.array(m.inliers_mask).ravel().astype(bool)
    ki = feats[i].getKeypoints(); kj = feats[j].getKeypoints()
    for mm, ok in zip(m.getMatches(), mask):
        if ok:
            pairs.append((i, j, *ki[mm.queryIdx].pt, *kj[mm.trainIdx].pt))
pairs = np.array(pairs)
print('pairs', len(pairs), 'image pairs', len(set(map(tuple, pairs[:, :2].astype(int)))))
# init: ray BA from OpenCV (rotations only used)
est = cv2.detail_HomographyBasedEstimator()
ok, cams = est.apply(feats, pm, None)
for c in cams: c.R = c.R.astype(np.float32)
ba = cv2.detail_BundleAdjusterRay(); ba.setConfThresh(1.0)
ok, cams = ba.apply(feats, pm, cams)
R0 = [np.array(c.R, np.float64) for c in cams]
f0 = float(np.median([c.focal for c in cams]))
N = len(imgs)
I = pairs[:, 0].astype(int); J = pairs[:, 1].astype(int)
P1 = pairs[:, 2:4]; P2 = pairs[:, 4:6]
cx, cy = w / 2, h / 2

def rays(P, f, k1):
    x = (P[:, 0] - cx) / f; y = (P[:, 1] - cy) / f
    r2 = x * x + y * y
    s = 1 + k1 * r2  # approximate undistortion
    v = np.stack([x * s, y * s, np.ones_like(x)], 1)
    return v / np.linalg.norm(v, axis=1, keepdims=True)

def unpack(p):
    rv = np.vstack([np.zeros(3), p[:3 * (N - 1)].reshape(N - 1, 3)])
    return rv, p[-2] * 1000, p[-1]

Rref = R0[0]
rv_init = [Rot.from_matrix(Rref.T @ R).as_rotvec() for R in R0]  # relative to frame0

def resid(p):
    rv, f, k1 = unpack(p)
    Rm = Rot.from_rotvec(rv).as_matrix()
    a = np.einsum('nij,nj->ni', Rm[I], rays(P1, f, k1))
    b = np.einsum('nij,nj->ni', Rm[J], rays(P2, f, k1))
    return ((a - b) * f).ravel()

p0 = np.concatenate([np.array(rv_init[1:]).ravel(), [f0 / 1000, 0.0]])
# sparsity
M = len(pairs); S = lil_matrix((3 * M, len(p0)), dtype=int)
for k in range(M):
    for idx in (I[k], J[k]):
        if idx > 0:
            S[3 * k:3 * k + 3, 3 * (idx - 1):3 * idx] = 1
    S[3 * k:3 * k + 3, -2:] = 1
res = least_squares(resid, p0, jac_sparsity=S, loss='soft_l1', f_scale=2.0, x_scale='jac', max_nfev=200, verbose=1)
rv, f, k1 = unpack(res.x)
r = resid(res.x).reshape(-1, 3); e = np.linalg.norm(r, axis=1)
print('focal', f, 'k1', k1, 'median err px', np.median(e), '90%', np.percentile(e, 90), time.time() - t)
Rs = [Rref @ Rot.from_rotvec(v).as_matrix() for v in rv]
json.dump({'files': files, 'cams': [{'f': f, 'k1': k1, 'ppx': cx, 'ppy': cy, 'R': R.tolist()} for R in Rs]}, open('cams.json', 'w'))

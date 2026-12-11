import cv2, numpy as np, json, sys
d = json.load(open('cams.json'))
Rs = [np.array(c['R'], np.float32) for c in d['cams']]
Rs = cv2.detail.waveCorrect(Rs, cv2.detail.WAVE_CORRECT_HORIZ)
Rs = [np.array(R, np.float64) for R in Rs]
# yaw 0 = viewing direction of first frame
f0 = Rs[0] @ np.array([0, 0, 1.0])
yaw0 = np.arctan2(f0[0], f0[2])
c, s = np.cos(-yaw0), np.sin(-yaw0)
Ry = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
Rs = [Ry @ R for R in Rs]
W = int(sys.argv[1]) if len(sys.argv) > 1 else 4096
H = W // 2
lon = (np.arange(W) + 0.5) / W * 2 * np.pi - np.pi
lat = np.pi / 2 - (np.arange(H) + 0.5) / H * np.pi
LON, LAT = np.meshgrid(lon, lat)
dirs = np.stack([np.cos(LAT) * np.sin(LON), -np.sin(LAT), np.cos(LAT) * np.cos(LON)], -1)
acc = np.zeros((H, W, 3), np.float64); wacc = np.zeros((H, W), np.float64)
best = np.zeros((H, W), np.float64)
log = []
for fn, cam, R in zip(d['files'], d['cams'], Rs):
    im = cv2.imread(fn).astype(np.float32)
    h, w = im.shape[:2]
    f, ppx, ppy = cam['f'], cam['ppx'], cam['ppy']
    pc = dirs @ R  # = (R^T d) per pixel
    z = pc[..., 2]
    valid = z > 0.1
    xu = pc[..., 0] / np.maximum(z, 1e-6); yu = pc[..., 1] / np.maximum(z, 1e-6)
    k1 = cam.get('k1', 0.0); xd, yd = xu.copy(), yu.copy()
    for _ in range(4):
        s_ = 1 + k1 * (xd * xd + yd * yd); xd = xu / s_; yd = yu / s_
    valid = valid & (np.abs(xu) < 0.45) & (np.abs(yu) < 0.75)
    err = np.abs(xd * (1 + k1 * (xd*xd+yd*yd)) - xu) + np.abs(yd * (1 + k1 * (xd*xd+yd*yd)) - yu)
    valid = valid & (err < 1e-3)
    u = np.where(valid, f * xd + ppx, -1)
    v = np.where(valid, f * yd + ppy, -1)
    inside = valid & (u >= 0) & (u < w - 1) & (v >= 0) & (v < h - 1)
    wu = 1 - np.abs(u - w / 2) / (w / 2); wv = 1 - np.abs(v - h / 2) / (h / 2)
    wt = np.where(inside, np.clip(wu, 0, 1) * np.clip(wv, 0, 1), 0) ** 4
    samp = cv2.remap(im, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    acc += samp * wt[..., None]; wacc += wt
    fw = R @ np.array([0, 0, 1.0])
    log.append({'file': fn, 'yaw': float(np.degrees(np.arctan2(fw[0], fw[2]))), 'pitch': float(np.degrees(np.arcsin(-fw[1])))})
out = acc / np.maximum(wacc, 1e-9)[..., None]
out[wacc < 1e-6] = 0
cv2.imwrite('pano.jpg', np.clip(out, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 92])
cov = (wacc > 1e-6)
print('coverage %.1f%%' % (100 * cov.mean()))
rows = cov.any(1); print('lat range covered', np.degrees(lat[rows].max()), np.degrees(lat[rows].min()))
json.dump({'Rs': [R.tolist() for R in Rs], 'focal': float(np.median([c['f'] for c in d['cams']])), 'frames': log}, open('pose.json', 'w'), indent=1)


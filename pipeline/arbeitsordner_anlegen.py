"""Legt die Arbeitsordner an, die die Pipeline-Skripte erwarten (sie arbeiten mit Pfaden relativ zum aktuellen Ordner).

  python pipeline/arbeitsordner_anlegen.py --work arbeit
ergibt
  arbeit/panorama/   g/ (Drehvideo 1 fps), q/ (Testbilder +0,5 s), cams.json, pose.json, ref.json
                     -> dort laufen calib2.py, render.py, localize.py
  arbeit/karte/      img2/ (Rundgang 2 fps + r_*), q/ (Rundgang-Testbilder q_NNN, 1 fps ab 0,25 s), g/, qd/ (Drehvideo-Testbilder),
                     sparse3/0 (COLMAP-Modell), frame.json, pairs.txt, A_pano2local.npy, marker_local.npy, db2_*/db5_*.npy,
                     ref.json, pose.json, ref_desc.bin, ref_rays.bin
                     -> dort laufen sfm2.py, map3.py, builddb2/3/5.py, pnptest2.py, markertest.py
Alles wird kopiert (keine Verknüpfungen; funktioniert auch unter Windows). Mit --leer werden nur die Eingaben
(Bilder, Kalibrierung) kopiert, nicht die Zwischenergebnisse, um die Pipeline von vorn laufen zu lassen.
"""
import argparse, os, shutil
P = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
D = os.path.join(P, 'daten')

def cp(src, dst):
    if os.path.isdir(src): shutil.copytree(src, dst, dirs_exist_ok=True)
    else: os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--work', default='arbeit'); ap.add_argument('--leer', action='store_true'); a = ap.parse_args()
    pa, ka = os.path.join(a.work, 'panorama'), os.path.join(a.work, 'karte')
    B, R, K = os.path.join(D, 'bilder'), os.path.join(D, 'referenz_panorama'), os.path.join(D, 'karte')
    cp(os.path.join(B, 'drehvideo_1fps'), os.path.join(pa, 'g')); cp(os.path.join(B, 'drehvideo_testbilder'), os.path.join(pa, 'q'))
    cp(os.path.join(R, 'ref.json'), os.path.join(pa, 'ref.json'))
    if not a.leer:
        for f in ['cams.json', 'pose.json']: cp(os.path.join(R, f), os.path.join(pa, f))
    cp(os.path.join(B, 'rundgang_2fps'), os.path.join(ka, 'img2')); cp(os.path.join(B, 'rundgang_testbilder_1fps'), os.path.join(ka, 'q'))
    cp(os.path.join(B, 'drehvideo_1fps'), os.path.join(ka, 'g')); cp(os.path.join(B, 'drehvideo_testbilder'), os.path.join(ka, 'qd'))
    for f in ['ref.json', 'pose.json', 'ref_desc.bin', 'ref_rays.bin']: cp(os.path.join(R, f), os.path.join(ka, f))
    if not a.leer:
        cp(os.path.join(K, 'colmap_modell'), os.path.join(ka, 'sparse3', '0'))
        for f in ['frame.json', 'pairs.txt', 'A_pano2local.npy', 'marker_local.npy', 'db2_desc.npy', 'db2_xyz.npy', 'db2_src.npy', 'db5_desc.npy', 'db5_xyz.npy']:
            cp(os.path.join(K, f), os.path.join(ka, f))
    print('angelegt:', os.path.abspath(a.work))

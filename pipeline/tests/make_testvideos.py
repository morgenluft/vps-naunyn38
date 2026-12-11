"""Erzeugt Kamera-Testvideos (.y4m) für die Browser-Tests aus Einzelbildern des Pakets (braucht ffmpeg).
  still.y4m  Markierung (Drehvideo-Bild 001)
  walk.y4m   Rundgang-Bild w_0120 (ca. 8 m vor der Fassade)
  stoerung.y4m  6 s klares Bild, dann 25 s künstlich verschlechtert (Unschärfe, wenig Kontrast, Rauschen) – Test 'schwache Ortung'
  python pipeline/tests/make_testvideos.py --out testvideos
"""
import argparse, os, subprocess
from _browser import PAKET

def ff(*args): subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], check=True)

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--out', default='testvideos'); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); B = os.path.join(PAKET, 'daten', 'bilder')
    m = os.path.join(B, 'drehvideo_1fps', sorted(os.listdir(os.path.join(B, 'drehvideo_1fps')))[0])
    ff('-loop', '1', '-i', m, '-t', '4', '-r', '15', '-pix_fmt', 'yuv420p', os.path.join(a.out, 'still.y4m'))
    ff('-loop', '1', '-i', os.path.join(B, 'rundgang_2fps', 'w_0120.jpg'), '-t', '4', '-r', '15', '-pix_fmt', 'yuv420p', os.path.join(a.out, 'walk.y4m'))
    A, S = os.path.join(a.out, '_a.y4m'), os.path.join(a.out, '_b.y4m')
    ff('-loop', '1', '-i', m, '-t', '6', '-r', '10', '-pix_fmt', 'yuv420p', A)
    ff('-loop', '1', '-i', m, '-t', '25', '-r', '10', '-vf', 'gblur=sigma=2.9,eq=contrast=0.36:brightness=0.13,noise=alls=34:allf=t', '-pix_fmt', 'yuv420p', S)
    ff('-i', A, '-i', S, '-filter_complex', '[0][1]concat=n=2:v=1', '-pix_fmt', 'yuv420p', os.path.join(a.out, 'stoerung.y4m'))
    os.remove(A); os.remove(S); print('fertig:', os.listdir(a.out))

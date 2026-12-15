"""Sichtbarkeits-Zuordnung für den Abgleich im Browser (ab v3.6).

Schreibt in den Server-Datenordner:
  map_src.bin   n × uint16 LE: für jedes Kartenmerkmal die Nummer der Aufnahme-Kamera in meta.cams,
                65535 = Panorama-Merkmal (gesehen vom Standpunkt der Markierung, alle Richtungen)
  map_meta.json ergänzt um  cams: [[x, y, z, fx, fy, fz], ...]  (Kameramitte in m und Blickrichtung,
                lokaler Rahmen, y oben) und  src_pano: 65535.  Alle übrigen Felder bleiben unverändert,
                auch 'created' (map_desc.bin / map_xyz.bin ändern sich nicht).

Die Karte (map_desc.bin) besteht aus db2 (Rundgang-Merkmale, Quelle in db2_src.npy = Nummer des Bildes w_NNNN)
gefolgt von den Panorama-Merkmalen. Das Skript prüft, dass map_desc.bin wirklich mit db2_desc.npy beginnt.

  python pipeline/karte/export_sichtbarkeit.py --karte arbeit/karte/alt --modell arbeit/karte/sparse3/0 \\
      --frame arbeit/karte/frame.json --daten daten/server_vps-daten
"""
import argparse, json, os, sys
import numpy as np, pycolmap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_frame import to_local_fn

PANO = 65535

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--karte', required=True, help='Ordner mit db2_desc.npy und db2_src.npy (Stand der Server-Karte)')
    ap.add_argument('--modell', required=True, help='COLMAP-Modell mit den Rundgang-Bildern w_NNNN')
    ap.add_argument('--frame', required=True, help='frame.json (COLMAP -> lokal)')
    ap.add_argument('--daten', required=True, help='Server-Datenordner (map_desc.bin, map_meta.json); wird ergänzt')
    a = ap.parse_args()
    D = np.fromfile(os.path.join(a.daten, 'map_desc.bin'), np.uint8).reshape(-1, 32)
    d2 = np.load(os.path.join(a.karte, 'db2_desc.npy')); s2 = np.load(os.path.join(a.karte, 'db2_src.npy'))
    assert len(d2) == len(s2) <= len(D), 'db2 passt nicht zur Karte'
    assert np.array_equal(D[:len(d2)], d2), 'map_desc.bin beginnt nicht mit db2_desc.npy – falscher Kartenstand'
    T, Mw = to_local_fn(json.load(open(a.frame)))
    r = pycolmap.Reconstruction(a.modell)
    pose = {}
    for im in r.images.values():
        if not im.name.startswith('w_'): continue
        cw = im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
        R = cw.rotation.matrix(); c = T(-R.T @ np.array(cw.translation))[0]
        f = Mw @ R[2]; f /= np.linalg.norm(f)
        pose[int(im.name[2:6])] = [round(float(v), 3) for v in c] + [round(float(v), 4) for v in f]
    ids = sorted(set(int(v) for v in s2))
    missing = [i for i in ids if i not in pose]
    assert not missing, f'Bilder fehlen im Modell: {missing[:5]}'
    pos = {w: k for k, w in enumerate(ids)}
    src = np.full(len(D), PANO, '<u2'); src[:len(s2)] = [pos[int(v)] for v in s2]
    src.tofile(os.path.join(a.daten, 'map_src.bin'))
    mp = os.path.join(a.daten, 'map_meta.json'); meta = json.load(open(mp, encoding='utf-8'))
    meta['cams'] = [pose[i] for i in ids]; meta['src_pano'] = PANO
    json.dump(meta, open(mp, 'w', encoding='utf-8'), ensure_ascii=False)
    print(f'map_src.bin: {len(D)} Merkmale, {len(s2)} aus {len(ids)} Rundgang-Bildern, {len(D) - len(s2)} Panorama')

if __name__ == '__main__':
    main()

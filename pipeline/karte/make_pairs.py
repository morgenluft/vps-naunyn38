"""Erzeugt die Bildpaarliste pairs.txt für den COLMAP-Abgleich (sfm2.py).

Regeln (rekonstruiert, ergibt exakt die verwendete Liste mit 14.350 Paaren):
  1. Referenzbilder r_* (Drehvideo) untereinander: alle Paare.
  2. Jedes Referenzbild gegen jedes ungerade Rundgang-Bild w_0001, w_0003, ... (1 Bild pro Sekunde).
  3. Rundgang untereinander: alle Paare mit bis zu 10 Bildern Abstand (= 5 s),
     dazu alle Paare zwischen ungeraden Bildern (Schleifenschluss über den ganzen Rundgang).

Aufruf:  python make_pairs.py --images daten/bilder/rundgang_2fps --out pairs.txt
"""
import argparse, os

def make_pairs(names, near=10):
    r = sorted(n for n in names if n.startswith('r_'))
    w = sorted(n for n in names if n.startswith('w_'))
    idx = {n: int(n[2:6]) for n in w}
    pairs = []
    for a in range(len(r)):
        for b in range(a + 1, len(r)):
            pairs.append((r[a], r[b]))
    for a in r:
        for b in w:
            if idx[b] % 2 == 1:
                pairs.append((a, b))
    for a in range(len(w)):
        for b in range(a + 1, len(w)):
            i, j = idx[w[a]], idx[w[b]]
            if j - i <= near or (i % 2 == 1 and j % 2 == 1):
                pairs.append((w[a], w[b]))
    return pairs

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--images', required=True, help='Ordner mit w_NNNN.jpg und r_NNN.jpg')
    ap.add_argument('--out', default='pairs.txt')
    ap.add_argument('--near', type=int, default=10, help='alle Rundgang-Paare bis zu diesem Bildabstand')
    a = ap.parse_args()
    names = [n for n in os.listdir(a.images) if n.lower().endswith('.jpg')]
    P = make_pairs(names, a.near)
    with open(a.out, 'w') as f:
        for x, y in P: f.write(f'{x} {y}\n')
    print(len(P), 'Paare ->', a.out)

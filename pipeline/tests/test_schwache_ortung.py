"""Test 'schwache Ortung' (Version 3.3): Kamera zeigt erst 6 s ein klares Bild, dann ein künstlich verschlechtertes.
Erwartung: Ortungen gehen weiter, einige als schwach (12–24 Punkte), Merkmalszahl springt auf 2000.
  python pipeline/tests/make_testvideos.py --out testvideos
  python pipeline/tests/test_schwache_ortung.py --cam testvideos/stoerung.y4m --sekunden 32
"""
import argparse, sys, asyncio
import test_headless
if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--cam', required=True); ap.add_argument('--sekunden', type=int, default=32)
    ap.add_argument('--chrome'); a = ap.parse_args()
    sys.argv = [sys.argv[0], '--cam', a.cam, '--name', 'schwach', '--sekunden', str(a.sekunden)] + (['--chrome', a.chrome] if a.chrome else [])
    p = test_headless.argparse.ArgumentParser()
    p.add_argument('--cam'); p.add_argument('--name'); p.add_argument('--sekunden', type=int); p.add_argument('--extra', default='')
    p.add_argument('--web', default=test_headless.WEB); p.add_argument('--daten', default=test_headless.DATEN); p.add_argument('--chrome')
    asyncio.run(test_headless.main(p.parse_args()))

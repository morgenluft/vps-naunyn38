"""Headless-Gehtest: die 122 Rundgang-Testbilder (q_NNN, je 1 s) laufen als Kamera-Video durch die Seite.

Erzeugt das Video bei Bedarf selbst (ffmpeg) und schreibt ein JSON mit Protokoll, Positionsverlauf (1 × pro s)
und den Schritten der angezeigten Position bei jedem Bild (ab 3.7 S.posDraw, davor S.pos).
Auswerten mit geh_auswertung.py. Immer main und Branch nacheinander auf derselben Maschine messen.

  python pipeline/tests/gehtest.py --name v37 --sekunden 150
  python pipeline/tests/gehtest.py --web ../main/web --name v36 --sekunden 150      # Vergleichsstand
  python pipeline/tests/gehtest.py --name v37_gyro0 --extra "&gyro=0"
"""
import argparse, asyncio, json, os, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from _browser import serve, prepare_root, launch, WEB, DATEN

def video(arbeit, ziel):
    if os.path.exists(ziel): return ziel
    q = os.path.join(arbeit, 'q', 'q_%03d.jpg')
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '1', '-i', q, '-r', '2', '-pix_fmt', 'yuv420p', ziel], check=True)
    return ziel

async def main(a):
    vid = video(a.arbeit, a.video)
    root = prepare_root(tempfile.mkdtemp(prefix='geh_'), a.web, a.daten)
    with serve(root) as base:
        async with async_playwright() as p:
            b = await launch(p, vid, a.chrome)
            ctx = await b.new_context(viewport={'width': 412, 'height': 860}); await ctx.grant_permissions(['camera'], origin=base)
            pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'{base}/index.html?cv=/opencv.js&data=/vps-daten/&debug=1&fn=1.529{a.extra}')
            await pg.wait_for_function("document.getElementById('go').disabled===false", timeout=180000)
            await pg.click('#go'); t0 = time.time(); track = []
            await pg.evaluate("""() => { window.__st = { n: 0, steps: [] }; let prev = null;
              const f = () => { const p = __S.posDraw !== undefined ? __S.posDraw : __S.pos;
                if (p && prev) { const d = Math.hypot(p[0]-prev[0], p[1]-prev[1], p[2]-prev[2]); __st.n++; if (d > 0.002) __st.steps.push(+d.toFixed(4)); }
                prev = p ? p.slice() : null; requestAnimationFrame(f); }; requestAnimationFrame(f); }""")
            while time.time() - t0 < a.sekunden:
                await pg.wait_for_timeout(1000)
                track.append(await pg.evaluate("__S.pos ? __S.pos.map(v=>+v.toFixed(3)) : null"))
            log = await pg.evaluate("__S.log.map(r=>({ok:r.ok,weak:!!r.weak,held:!!r.posHeld,sub:r.subset,art:r.subsetArt,snap:!!r.posSnap,yheld:!!r.yHeld,pset:r.pnpSet,y:r.py,inl:r.inliers,pairs:r.pairs,ms:Math.round(r.ms),p:r.ok?[r.px,r.py,r.pz]:null}))")
            st = await pg.evaluate("__st")
            os.makedirs(a.out, exist_ok=True); ziel = os.path.join(a.out, f'geh_{a.name}.json')
            json.dump({'track': track, 'log': log, 'errs': errs, 'frames': st['n'], 'steps': st['steps']}, open(ziel, 'w'))
            print(ziel, '|', len(log), 'Abgleiche,', sum(1 for r in log if r['ok']), 'geortet, Fehler:', errs or 'keine')
            await b.close()

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--web', default=WEB); ap.add_argument('--daten', default=DATEN)
    ap.add_argument('--arbeit', default='arbeit/karte', help='Arbeitsordner mit q/ (pipeline/arbeitsordner_anlegen.py)')
    ap.add_argument('--video', default='testvideos/gehtest_q.y4m')
    ap.add_argument('--name', required=True); ap.add_argument('--sekunden', type=int, default=150)
    ap.add_argument('--extra', default='', help='weitere URL-Parameter, z. B. "&gyro=0"')
    ap.add_argument('--out', default='testergebnisse'); ap.add_argument('--chrome', default=None)
    asyncio.run(main(ap.parse_args()))

"""Startet die Seite (web/index.html) mit simulierter Kamera, wartet, gibt das Protokoll aus und speichert Bildschirmfotos.

  python pipeline/tests/test_headless.py --cam still.y4m --name markierung --sekunden 25 [--extra "&fn=1.40"]
Ausgabe je Abgleich: ok, schwach, Paare, passende Punkte, Rückprojektion px, Position [x,y,z] m, Gierwinkel, Neigung,
f/Breite, Merkmalszahl, Kartenausschnitt, ms, Verwerfungsgrund. Bildschirmfotos: <name>_1.png, <name>_edges.png, <name>_pano.png
"""
import argparse, asyncio, os, tempfile, time
from playwright.async_api import async_playwright
from _browser import serve, prepare_root, launch, WEB, DATEN

async def main(a):
    root = prepare_root(tempfile.mkdtemp(prefix='vps_'), a.web, a.daten)
    with serve(root) as base:
        async with async_playwright() as p:
            b = await launch(p, a.cam, a.chrome)
            ctx = await b.new_context(viewport={'width': 412, 'height': 860}, device_scale_factor=1)
            await ctx.grant_permissions(['camera'], origin=base)
            pg = await ctx.new_page(); logs = []
            pg.on('console', lambda m: logs.append(f'{m.type}: {m.text}')); pg.on('pageerror', lambda e: logs.append(f'PAGEERROR: {e}'))
            t0 = time.time()
            await pg.goto(f'{base}/index.html?cv=/opencv.js&data=/vps-daten/&debug=1{a.extra}')
            await pg.wait_for_function("/bereit|Karte:|nicht|prüfen/.test(document.getElementById('refState').textContent)", timeout=180000)
            print('Zustand:', await pg.text_content('#refState'), f'({time.time()-t0:.0f} s)')
            await pg.wait_for_function("document.getElementById('go').disabled===false", timeout=60000)
            await pg.click('#go'); await pg.wait_for_timeout(a.sekunden * 1000)
            await pg.screenshot(path=f'{a.name}_1.png')
            rows = await pg.evaluate("__S.log.map(r => [r.ok, !!r.weak, r.pairs, r.inliers, +(r.reproj||0).toFixed(2), [r.px,r.py,r.pz].map(v=>+(v||0).toFixed(2)), +(r.yaw||0).toFixed(1), +(r.pitch||0).toFixed(1), +(r.focalNorm||0).toFixed(3), r.nfeat, r.subset, Math.round(r.ms), r.reject||'', r.error||''])")
            for r in rows: print(r)
            for mode in ['edges', 'pano']:
                await pg.click('#bOverlay'); await pg.wait_for_timeout(1500); await pg.screenshot(path=f'{a.name}_{mode}.png')
            print('\n'.join(l for l in logs if 'error' in l.lower())[-3000:] or 'keine Fehler in der Konsole')
            await b.close()

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--cam', required=True, help='.y4m-Datei als Kamerabild'); ap.add_argument('--name', default='test')
    ap.add_argument('--sekunden', type=int, default=25); ap.add_argument('--extra', default='', help='weitere URL-Parameter, z. B. "&fn=1.40"')
    ap.add_argument('--web', default=WEB); ap.add_argument('--daten', default=DATEN); ap.add_argument('--chrome')
    asyncio.run(main(ap.parse_args()))

"""Prüft, dass das Protokoll ein Neuladen übersteht (Knopf 'Letztes Protokoll' + CSV-Download).
  python pipeline/tests/test_protokoll_speichern.py --cam still.y4m
"""
import argparse, asyncio, tempfile
from playwright.async_api import async_playwright
from _browser import serve, prepare_root, launch, WEB, DATEN

async def main(a):
    root = prepare_root(tempfile.mkdtemp(prefix='vps_'), a.web, a.daten)
    with serve(root) as base:
        async with async_playwright() as p:
            b = await launch(p, a.cam, a.chrome)
            ctx = await b.new_context(viewport={'width': 412, 'height': 860}, accept_downloads=True)
            await ctx.grant_permissions(['camera'], origin=base)
            pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
            await pg.goto(f'{base}/index.html?cv=/opencv.js&data=/vps-daten/')
            await pg.wait_for_function("!document.getElementById('go').disabled", timeout=180000)
            await pg.click('#go'); await pg.wait_for_timeout(15000)
            await pg.reload(); await pg.wait_for_function("!document.getElementById('go').disabled", timeout=180000)
            sichtbar = await pg.is_visible('#goPrev'); print('Knopf sichtbar:', sichtbar, await pg.text_content('#goPrev'))
            async with pg.expect_download() as d: await pg.click('#goPrev')
            txt = open(await (await d.value).path(), encoding='utf-8').read().splitlines()
            print(len(txt) - 1, 'Zeilen; Kopf:', txt[0][:80]); print('Fehler:', errs or 'keine')
            await b.close()
            assert sichtbar and len(txt) > 2

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--cam', required=True); ap.add_argument('--web', default=WEB); ap.add_argument('--daten', default=DATEN); ap.add_argument('--chrome')
    asyncio.run(main(ap.parse_args()))

"""Erzeugt die Panorama-Referenzdaten (ref_desc.bin, ref_rays.bin, ref_meta.json, pano.jpg, edges.png) im Browser
und lädt sie heraus. Die Erzeugung steckt in der v2-Seite (web/index_v2_nur_drehung.html, Knopf 'Drehvideo wählen'),
NICHT in der aktuellen web/index.html. Die v2-Seite rechnet ORB auf gerenderten Panorama-Ausschnitten und
gerade Kanten (HoughLinesP); die Kalibrierung (ref.json: f, k1, Schlüsselbilder mit Zeit und Drehung) wird vom Skript in die Seite eingesetzt.

  python pipeline/panorama/export_ref_aus_browser.py --video V_20261207_084953_ES5_1.mp4 --out neu_referenz
Dauer: ca. 5–15 Minuten (headless, ohne GPU). Ergebnis wird von pipeline/karte/builddb5.py gebraucht.
"""
import argparse, asyncio, base64, json, os, shutil, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tests'))
from playwright.async_api import async_playwright
from _browser import serve, launch, PAKET

async def main(a):
    root = tempfile.mkdtemp(prefix='vps_ref_')
    html = open(os.path.join(PAKET, 'web', 'index_v2_nur_drehung.html'), encoding='utf-8').read()
    ref = json.load(open(a.ref, encoding='utf-8'))
    i = html.index('const REF = '); j = html.index('\n', i)          # eingebaute Kalibrierung durch ref.json ersetzen
    html = html[:i] + 'const REF = ' + json.dumps(ref) + ';' + html[j:]
    open(os.path.join(root, 'index.html'), 'w', encoding='utf-8').write(html)
    shutil.copy(os.path.join(PAKET, 'web', 'opencv.js'), root)
    os.makedirs(a.out, exist_ok=True)
    with serve(root) as base:
        async with async_playwright() as p:
            b = await launch(p, None, a.chrome)
            pg = await (await b.new_context()).new_page()
            await pg.goto(f'{base}/index.html?cv=/opencv.js&pano={a.pano}&noremote=1')
            await pg.wait_for_function("/Noch|bereit|Eine/.test(document.getElementById('refState').textContent)", timeout=180000)
            await pg.set_input_files('#pick', a.video)
            await pg.wait_for_function("/bereit|Fehler/.test(document.getElementById('refState').textContent)", timeout=a.timeout * 1000)
            print(await pg.text_content('#refState'))
            js = """async k => { const d = await IDB.get(REF_KEY); let b;
              if (k==='desc') b = new Blob([d.desc]); else if (k==='rays') b = new Blob([d.rays]); else b = d[k];
              return await new Promise(r=>{const fr=new FileReader();fr.onload=()=>r(fr.result);fr.readAsDataURL(b);}); }"""
            for k, fn in [('desc', 'ref_desc.bin'), ('rays', 'ref_rays.bin'), ('pano', 'pano.jpg'), ('edges', 'edges.png')]:
                d = await pg.evaluate(js, k); open(os.path.join(a.out, fn), 'wb').write(base64.b64decode(d.split(',')[1]))
            meta = await pg.evaluate("(async()=>{const d=await IDB.get(REF_KEY);return {n:d.n,PW:d.PW,PH:d.PH,created:d.created}})()")
            json.dump(meta, open(os.path.join(a.out, 'ref_meta.json'), 'w')); print(meta)
            await b.close()

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--video', required=True, help='Drehvideo (Original, mp4)')
    ap.add_argument('--ref', default=os.path.join(PAKET, 'daten', 'referenz_panorama', 'ref.json'))
    ap.add_argument('--out', required=True); ap.add_argument('--pano', type=int, default=4096)
    ap.add_argument('--timeout', type=int, default=1800, help='Sekunden'); ap.add_argument('--chrome')
    asyncio.run(main(ap.parse_args()))

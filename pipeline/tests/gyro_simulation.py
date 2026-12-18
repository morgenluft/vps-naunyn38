"""Gyroskop-Simulation (für Seiten ab v3.7; auf älteren gibt es kein direktes Gyroskop): schickt nachgestellte devicemotion-/deviceorientation-Ereignisse an die Seite.

Drehung um die Senkrechte bei hochkant gehaltenem Handy (beta 80°), deviceorientation absichtlich verspätet.
rotationRate nach W3C: alpha um x, beta um y, gamma um z (Fall 'Achsen wie bis 3.7.0' schickt die alte, falsche Zuordnung).
Gemessen wird die Abweichung von S.Rdev zur Wahrheit beim Drehen und danach in Ruhe, dazu Gyroskop-Status und Lag.
Braucht testvideos/still.y4m (make_testvideos.py). Optional: Pfad zu einem anderen web/-Ordner als Vergleich.

  python pipeline/tests/gyro_simulation.py [web-ordner]
"""
import asyncio, os, sys, tempfile, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.async_api import async_playwright
from _browser import serve, prepare_root, launch, WEB, DATEN
SIM = r"""
(async ({rateScale, lat, W, achsen}) => {
  // Wahrheit: Drehung um die Gerätachse z mit 40°/s, dann 1 s Ruhe; deviceorientation kommt 'lat' ms verspätet
  const t0 = performance.now(), errs = [];
  const truth = t => { const s = Math.min(Math.max(t - 0.7, 0), 2.0); return 10 + W * s; };   // alpha in Grad
  const Rz = a => { a *= Math.PI/180; const c = Math.cos(a), s = Math.sin(a); return [c,-s,0, s,c,0, 0,0,1]; };
  for (let k = 0; k < 210 && performance.now() - t0 < 5000; k++) {
    await new Promise(r => setTimeout(r, 16));
    const t = (performance.now() - t0) / 1000, w = t > 0.7 && t < 2.7 ? W : 0;
    // Drehrate in Geräteachsen (x rechts, y oben, z aus dem Bildschirm): Drehung um die Senkrechte bei beta 80° ergibt
    // w·(0, sin 80°, cos 80°). Spezifikation/Browser: alpha um x, beta um y, gamma um z; 'alt' = falsche Zuordnung bis 3.7.0
    const wy = w * Math.sin(80*Math.PI/180) * rateScale, wz = w * Math.cos(80*Math.PI/180) * rateScale;
    const rr = achsen === 'alt' ? { alpha: wz, beta: 0, gamma: wy } : { alpha: 0, beta: wy, gamma: wz };
    window.dispatchEvent(new DeviceMotionEvent('devicemotion', { rotationRate: rr, interval: 16 }));
    window.dispatchEvent(new DeviceOrientationEvent('deviceorientation', { alpha: truth(Math.max(0, t - lat/1000)), beta: 80, gamma: 0 }));
    if (k > 3 && __S.Rdev) { // Kamera->Erde der Wahrheit vergleichen (nur Gierwinkel relevant)
      const D = [1,0,0, 0,-1,0, 0,0,-1], cb = Math.cos(80*Math.PI/180), sb = Math.sin(80*Math.PI/180);
      const mul = (a,b) => { const r=[]; for (let i=0;i<3;i++) for (let j=0;j<3;j++) r[i*3+j]=a[i*3]*b[j]+a[i*3+1]*b[3+j]+a[i*3+2]*b[6+j]; return r; };
      const Rt = mul(mul(Rz(truth(t)), [1,0,0, 0,cb,-sb, 0,sb,cb]), D);
      const r = mul(__S.Rdev, [Rt[0],Rt[3],Rt[6],Rt[1],Rt[4],Rt[7],Rt[2],Rt[5],Rt[8]]);
      errs.push([+t.toFixed(2), Math.acos(Math.max(-1, Math.min(1, (r[0]+r[4]+r[8]-1)/2))) * 180/Math.PI]);
    }
  }
  const dreh = errs.filter(e => e[0] > 1.0 && e[0] < 2.6).map(e => e[1]).sort((a,b)=>a-b), ruhe = errs.filter(e => e[0] > 3.2).map(e => e[1]).sort((a,b)=>a-b);
  const md = a => a.length ? +a[a.length>>1].toFixed(2) : null;
  return { gyro: __S.gyro, gyroOff: !!__S.gyroOff, drehungMed: md(dreh), drehungMax: dreh.length ? +dreh[dreh.length-1].toFixed(2) : null, nDreh: dreh.length, ruheMed: md(ruhe), lag: __S.lag, lagKey: typeof lagKey === 'function' ? lagKey() : null, gyroBad: __S.gyroBad || 0, lagN: __S.lagN,
     probe: errs.filter((e,i) => i % 25 === 0).map(e => [e[0], +e[1].toFixed(2)]) };
})
"""
async def run(base, ctx, q, rateScale, lat, pre=None, W=40, achsen='spec'):
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    if pre: await pg.add_init_script(pre)
    await pg.goto(base + '/index.html?cv=/opencv.js&data=/vps-daten/&debug=1&fn=1.529' + q)
    await pg.wait_for_function("document.getElementById('go').disabled===false", timeout=180000)
    await pg.click('#go'); await pg.wait_for_timeout(500)
    r = await pg.evaluate(SIM, {'rateScale': rateScale, 'lat': lat, 'W': W, 'achsen': achsen}); await pg.close(); r['fehler'] = errs or 'keine'; return r
async def main():
    root = prepare_root(tempfile.mkdtemp(prefix='gyro_'), sys.argv[1] if len(sys.argv) > 1 else WEB, DATEN)
    with serve(root) as base:
        async with async_playwright() as p:
            b = await launch(p, os.path.join('testvideos', 'still.y4m'))
            ctx = await b.new_context(); await ctx.grant_permissions(['camera'], origin=base)
            for name, args in [
                ('Gyroskop an, 40°/s, Lage 50 ms verspätet   ', dict(q='', rateScale=1, lat=50)),
                ('?gyro=0,     40°/s, Lage 50 ms verspätet   ', dict(q='&gyro=0', rateScale=1, lat=50)),
                ('Gyroskop an, 160°/s, Lage 160 ms verspätet ', dict(q='', rateScale=1, lat=160, W=160)),
                ('?gyro=0,     160°/s, Lage 160 ms verspätet ', dict(q='&gyro=0', rateScale=1, lat=160, W=160)),
                ('Gyroskop in rad/s (falsche Einheit)       ', dict(q='', rateScale=3.14159/180, lat=50)),
                ('Achsen wie bis 3.7.0 (alpha um z)         ', dict(q='', rateScale=1, lat=50, achsen='alt')),
                ('gemerkt: cap_gyro = 120 ms                ', dict(q='', rateScale=1, lat=0, pre="localStorage.setItem('vps3_lag_cap_gyro','120')")),
                ('nur cap_ori = 150 ms gemerkt, Gyroskop an ', dict(q='', rateScale=1, lat=0, pre="localStorage.clear(); localStorage.setItem('vps3_lag_cap_ori','150')")),
            ]:
                a = dict(args); r = await run(base, ctx, a.pop('q'), a.pop('rateScale'), a.pop('lat'), a.pop('pre', None), a.pop('W', 40), a.pop('achsen', 'spec')); r.pop('probe', None)
                print(name, r, flush=True)
            await b.close()
asyncio.run(main())

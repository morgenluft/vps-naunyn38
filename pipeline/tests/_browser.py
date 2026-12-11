"""Gemeinsame Hilfen für die Browser-Tests: lokaler HTTP-Server + Chrome/Chromium mit simulierter Kamera.

Chrome-Pfad: --chrome oder Umgebungsvariable CHROME; sonst das von Playwright mitgelieferte Chromium
(einmalig: `python -m playwright install chromium`). Kamerabild: .y4m-Datei, z. B.
  ffmpeg -loop 1 -i daten/bilder/drehvideo_1fps/001.jpg -t 4 -r 15 -pix_fmt yuv420p still.y4m
"""
import contextlib, os, socket, subprocess, sys, time

PAKET = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
WEB = os.path.join(PAKET, 'web')
DATEN = os.path.join(PAKET, 'daten', 'server_vps-daten')

def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0)); return s.getsockname()[1]

@contextlib.contextmanager
def serve(root):
    """Statischer Server über `root`. Die Seite erwartet Kartendaten unter /vps-daten/ (Parameter data=)."""
    port = free_port()
    p = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1'], cwd=root,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try: yield f'http://127.0.0.1:{port}'
    finally: p.terminate()

def prepare_root(tmp, web=WEB, daten=DATEN):
    """Legt in `tmp` die Struktur an: index.html, opencv.js, vps-daten/ (Kopien bzw. Verknüpfungen)."""
    import shutil
    os.makedirs(tmp, exist_ok=True)
    for f in os.listdir(web):
        src = os.path.join(web, f)
        if os.path.isfile(src): shutil.copy(src, tmp)
    dd = os.path.join(tmp, 'vps-daten'); os.makedirs(dd, exist_ok=True)
    for f in os.listdir(daten): shutil.copy(os.path.join(daten, f), dd)
    return tmp

async def launch(p, cam=None, chrome=None, headless=True):
    args = ['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--ignore-gpu-blocklist']
    if cam: args += ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream', f'--use-file-for-fake-video-capture={os.path.abspath(cam)}']
    exe = chrome or os.environ.get('CHROME')
    return await p.chromium.launch(executable_path=exe, headless=headless, args=args) if exe else await p.chromium.launch(headless=headless, args=args)

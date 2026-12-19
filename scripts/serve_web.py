"""Start Nailong Motion Lab with only Python's standard library and the tracked assets."""
import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Timer
from urllib.parse import urlsplit
import webbrowser

ROOT = Path(__file__).resolve().parents[1] / 'assets'
WEB = ROOT / 'web'
MODELS = {f'/models/AvatarSample_{c}.vrm': ROOT / 'rigs/anime' / f'AvatarSample_{c}.vrm' for c in 'ABC'}


BANK = ROOT.parent / 'demo/assets/models/nailong'
RIGS = {f'/models/{file}': BANK / file for file in ('nailong.glb','nailong_showreel.glb')}
MODELS.update(RIGS)


class Viewer(SimpleHTTPRequestHandler):
    extensions_map = {**SimpleHTTPRequestHandler.extensions_map,
                      '.mjs': 'text/javascript', '.js': 'text/javascript', '.vrm': 'application/octet-stream'}

    def do_GET(self):
        if urlsplit(self.path).path == '/favicon.ico':
            self.send_response(204)
            self.end_headers()
            return
        super().do_GET()

    def translate_path(self, path):
        name = urlsplit(path).path
        if name in MODELS:
            return str(MODELS[name])
        return super().translate_path(path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--port',type=int,default=8137)
    parser.add_argument('--no-browser',action='store_true')
    args = parser.parse_args()
    for file in RIGS.values():
        if not file.is_file():
            raise FileNotFoundError(file)
    with ThreadingHTTPServer(('127.0.0.1',args.port),partial(Viewer,directory=str(WEB))) as server:
        url = f'http://127.0.0.1:{server.server_port}/'
        print(url,'Press Ctrl+C to stop.',flush=True)
        if not args.no_browser:
            Timer(.3,webbrowser.open,args=(url,)).start()
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass

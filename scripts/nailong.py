"""Bundle the supplied rig, ten animation tracks and WebGL modules for offline use."""
import base64
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "assets/web"
SOURCE = ROOT / "demo/assets/models/nailong"


def data(mime, content):
    return "data:" + mime + ";base64," + base64.b64encode(content).decode("ascii")


def viewer():
    page = (WEB / "index.html").read_text(encoding="utf8")
    css = (WEB / "nailong.css").read_text(encoding="utf8")
    page = page.replace('<link rel="stylesheet" href="./nailong.css">', f"<style>{css}</style>")
    def replace_modules(match):
        urls = json.loads(match[1])["imports"]
        urls["buffer-utils"] = "./vendor/utils/BufferGeometryUtils.js"
        modules = {}
        for name, filename in urls.items():
            code = (WEB / filename).read_bytes()
            code = code.replace(b"../utils/BufferGeometryUtils.js", b"buffer-utils")
            modules[name] = data("text/javascript", code)
        return '<script type="importmap">' + json.dumps({"imports": modules}) + '</script>'
    page, count = re.subn(r'<script type="importmap">(.*?)</script>', replace_modules, page, flags=re.S)
    assert count == 1
    script = (WEB / 'nailong.mjs').read_text(encoding='utf8')
    for name in ("nailong.glb", "nailong_showreel.glb"):
        assert script.count("./models/" + name) == 1
        script = script.replace("./models/" + name, data("model/gltf-binary", (SOURCE / name).read_bytes()))
    assert "</script" not in script.lower()
    tag = '<script type="module" src="./nailong.mjs"></script>'
    assert tag in page
    return page.replace(tag, '<script type="module">\n' + script + '\n</script>')


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else 'dist')
    out.mkdir(parents=True, exist_ok=True)
    target = out / "Nailong_Motion_Lab.html"
    target.write_text(viewer(), encoding="utf8", newline="\n")
    print(target, target.stat().st_size)

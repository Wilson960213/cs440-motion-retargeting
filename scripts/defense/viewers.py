"""Make the two interactive review pages usable from file:// without a server."""
import base64
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
WEB = ROOT / "assets/web"
LAB = ROOT / "results/defense/extension"


def data(mime, content):
    return "data:" + mime + ";base64," + base64.b64encode(content).decode("ascii")


def viewer():
    page = (WEB / "index.html").read_text(encoding="utf8")
    css = (WEB / "style.css").read_text(encoding="utf8")
    page = page.replace('<link rel="stylesheet" href="./style.css" />', f"<style>{css}</style>")
    # Modules embedded as data URLs need explicit names for every relative import.
    names = {
        "three": "vendor/three.module.min.js",
        "three-vrm": "vendor/three-vrm.module.min.js",
        "three/addons/controls/OrbitControls.js": "vendor/controls/OrbitControls.js",
        "three/addons/loaders/GLTFLoader.js": "vendor/loaders/GLTFLoader.js",
        "buffer-utils": "vendor/utils/BufferGeometryUtils.js",
        **{f"lab-{m}": m + ".mjs" for m in ("shoe_fit", "clearance", "playback")},
    }
    imports = {}
    for key, filename in names.items():
        code = (WEB / filename).read_bytes().replace(b"../utils/BufferGeometryUtils.js", b"buffer-utils")
        imports[key] = data("text/javascript", code)
    page, count = re.subn(r'(<script type="importmap">).*?(</script>)',
                          lambda m: m[1] + json.dumps({"imports": imports}) + m[2], page, flags=re.S)
    assert count == 1
    code = (WEB / "app.js").read_text(encoding="utf8")
    for m in ("shoe_fit", "clearance", "playback"):
        code = code.replace(f"'./{m}.mjs'", f"'lab-{m}'")
    assets = {}
    catalog = json.loads((WEB / "data/catalog.json").read_text(encoding="utf8"))
    for name in ["catalog"] + ["anim_" + a["id"] for a in catalog["avatars"]]:
        key = f"./data/{name}.json"
        assets[key] = data("application/json", (WEB / key).read_bytes())
    for avatar in catalog["avatars"]:
        path = ROOT / "assets/rigs/anime" / (avatar["id"] + ".vrm")
        assets["./" + avatar["vrm"]] = data("application/octet-stream", path.read_bytes())
    assert code.count("fetch(") == 2 and code.count("'./' + av.vrm") == 1
    code = code.replace("fetch(", "readLocal(").replace("'./' + av.vrm", "assets['./' + av.vrm]")
    setup = "const assets=" + json.dumps(assets) + ";\nconst readLocal=key=>fetch(assets[key]);\n"
    assert "</script" not in code.lower()
    page = page.replace('<script type="module" src="./app.js"></script>',
                        '<script type="module">\n' + setup + code + '\n</script>')
    return page.replace("</head>", """<!-- VRoid samples A/B/C by pixiv. Motion clips from Adobe Mixamo.
Three.js and @pixiv/three-vrm retain their original credits.
https://github.com/Wilson960213/cs440-motion-retargeting/blob/codex/defense-motion-lab/docs/asset_provenance.md -->
</head>""")


def lab():
    page = (LAB / "CS440_Lab.html").read_text(encoding="utf8")
    assert page.count('href="showcase.mp4"') == 1
    return page.replace('href="showcase.mp4"', 'download="showcase.mp4" href="' +
                        data('video/mp4', (LAB / "showcase.mp4").read_bytes()) + '"')


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    out.mkdir(exist_ok=True, parents=True)
    for name, render in [("Anime_Motion_Lab.html", viewer), ("CS440_Lab.html", lab)]:
        path = out / name
        path.write_text(render(), encoding="utf8", newline="\n")
        print(path, path.stat().st_size)

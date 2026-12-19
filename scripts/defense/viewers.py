"""Make the two interactive review pages usable from file:// without a server."""
import base64
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from nailong import viewer
LAB = ROOT / "results/defense/extension"


def data(mime, content):
    return "data:" + mime + ";base64," + base64.b64encode(content).decode("ascii")


def lab():
    page = (LAB / "CS440_Lab.html").read_text(encoding="utf8")
    assert page.count('href="showcase.mp4"') == 1
    return page.replace('href="showcase.mp4"', 'download="showcase.mp4" href="' +
                        data('video/mp4', (LAB / "showcase.mp4").read_bytes()) + '"')


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "dist")
    out.mkdir(exist_ok=True, parents=True)
    for name, render in [("Nailong_Motion_Lab.html", viewer), ("CS440_Lab.html", lab)]:
        path = out / name
        path.write_text(render(), encoding="utf8", newline="\n")
        print(path, path.stat().st_size)

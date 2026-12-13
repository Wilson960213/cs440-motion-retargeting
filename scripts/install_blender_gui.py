"""
Download + extract Blender 5.1.2 (Windows x64) into blender_gui/ on D drive.

The framework's bpy pip package only provides headless Python; this GUI build
lets you open retarget_demo.blend and orbit/drag the 3D character interactively.
Everything stays under the project directory (D drive); nothing installs to C.

Run: .venv\\Scripts\\python.exe scripts\\install_blender_gui.py
"""
import os
import sys
import time
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DEST = os.path.join(ROOT, "blender_gui")
VERSION = "5.1.2"
ZIP_NAME = f"blender-{VERSION}-windows-x64.zip"
MIRRORS = [
    f"https://mirrors.aliyun.com/blender/release/Blender5.1/{ZIP_NAME}",
    f"https://download.blender.org/release/Blender5.1/{ZIP_NAME}",
]


def main() -> int:
    os.makedirs(DEST, exist_ok=True)
    zip_path = os.path.join(DEST, ZIP_NAME)
    exe = os.path.join(DEST, f"blender-{VERSION}-windows-x64", "blender.exe")
    if os.path.exists(exe):
        print("already installed:", exe)
        return 0

    if not os.path.exists(zip_path):
        ok = False
        for url in MIRRORS:
            try:
                print("downloading", url, flush=True)
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                t = time.time()
                with urllib.request.urlopen(req, timeout=60) as r, open(zip_path, "wb") as f:
                    total = int(r.headers.get("Content-Length", 0))
                    got = 0
                    while True:
                        chunk = r.read(1024 * 1024)
                        if not chunk:
                            break
                        f.write(chunk)
                        got += len(chunk)
                        if total and (got * 100 // total) % 20 == 0:
                            print(f"  {got*100//total}%", flush=True)
                print(f"downloaded {got/1e6:.0f} MB in {time.time()-t:.0f}s", flush=True)
                ok = True
                break
            except Exception as e:
                print("  failed:", type(e).__name__, str(e)[:60], flush=True)
        if not ok:
            print("all mirrors failed")
            return 1

    print("extracting...", flush=True)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(DEST)
    print("installed:", exe, "exists:", os.path.exists(exe))
    return 0


if __name__ == "__main__":
    sys.exit(main())

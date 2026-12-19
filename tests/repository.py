"""Check the public entry points without installing Blender, Git or a Markdown renderer."""
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]


class Resources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.items = []

    def handle_starttag(self, tag, attrs):
        if tag in {"img", "video", "source", "script", "link", "audio"}:
            self.items.extend(v for k, v in attrs if k in {"src", "poster", "href"} and v)


def local(source, link):
    parts = urlsplit(link)
    if parts.scheme or parts.netloc or not parts.path:
        return False
    path = (source.parent / unquote(parts.path)).resolve()
    if not path.is_relative_to(ROOT) or not path.exists():
        raise AssertionError(f"{source.relative_to(ROOT)}: missing {link}")
    # Windows accepts the wrong case, but a Linux checkout and GitHub do not.
    base = ROOT
    for name in path.relative_to(ROOT).parts:
        if name not in {entry.name for entry in base.iterdir()}:
            raise AssertionError(f"{source.relative_to(ROOT)}: path case {link}")
        base /= name
    return True


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable assertions.")
    pages = [ROOT/"README.md", ROOT/"xx.md", ROOT/"scripts/README.md", ROOT/"results/README.md",
             *sorted((ROOT/"docs").rglob("*.md"))]
    count = 0
    for source in pages:
        text = source.read_text(encoding="utf-8")
        for dest in re.findall(r"\]\(([^)\n]+)\)", text):
            count += local(source, dest)
    for name in ("docs/cs440_final_report.html", "results/blender_real/index.html"):
        doc = Resources()
        source = ROOT/name
        doc.feed(source.read_text(encoding="utf-8"))
        count += sum(local(source, link) for link in doc.items)

    assert sorted(p.name for p in (ROOT/"docs").glob("*.pptx") if not p.name.startswith("~$")) == ["CS440_Defense.pptx","CS440_QA.pptx"]
    assert (ROOT/"docs/archive/E1-E4_baseline.pptx").is_file()
    assert {p.name for p in (ROOT/"scripts/diagnostics").glob("probe_*.py")} >= {
        "probe_footlock.py", "probe_ik.py", "probe_stance.py"}
    for p in [ROOT/"setup_env.bat", ROOT/"open_defense.bat", ROOT/"start_web_demo.bat",
              *(ROOT/"scripts/windows").glob("*.bat")]:
        text = p.read_text(encoding="ascii")
        assert ".workbuddy" not in text.lower(), p
        for path in re.findall(r'\b(?:scripts|tests|docs|experiments)\\[\w.\\-]+\.(?:py|pdf|pptx)\b', text):
            assert (ROOT/path.replace("\\", "/")).is_file(), (p.name, path)
    launcher = (ROOT/"scripts/windows/run_all_real.bat").read_text(encoding="ascii")
    assert "build_report.py" not in launcher and "defense.mjs" not in launcher
    # The independent review is an immutable snapshot, including its older conclusions.
    review = ROOT/"review"
    hashes = (review/"SHA256SUMS.txt").read_text(encoding="utf-8").splitlines()
    assert len(hashes) == 18
    for line in hashes:
        expected, name = line.split(maxsplit=1)
        assert sha256((review/name).read_bytes()).hexdigest() == expected, name
    print(f"PASS {count} local links and resources, deck layout, launchers, {len(hashes)} review hashes")


if __name__ == "__main__":
    main()

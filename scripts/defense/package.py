"""Cross-check the defense against E5–E8 and build a portable offline ZIP."""
import csv
import re
import subprocess
import sys
import zipfile
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET

import imageio_ffmpeg
import pymupdf

ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "docs"
STUDY = ROOT / "results/defense"
EXT = STUDY / "extension"
PORTFOLIO = ROOT / "results/portfolio"
PPT = DOC / "CS440_Defense.pptx"
PDF = DOC / "cs440_final_report.pdf"
GUIDE = DOC / "defense_guide.md"
MOVIE = STUDY / "contact.mp4"
FILM = EXT / "showcase.mp4"
LAB = EXT / "CS440_Lab.html"
BRANCH = "https://github.com/Wilson960213/cs440-motion-retargeting/blob/codex/defense-motion-lab/"


def records(path, **filters):
    with path.open(encoding="utf8") as f:
        return [r for r in csv.DictReader(f) if all(r[k] == v for k, v in filters.items())]


def average(rows, key):
    return mean(float(r[key]) for r in rows)


def decode(path, expected, fps="24 fps"):
    result = subprocess.run(
        [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-xerror", "-i", str(path),
         "-progress", "pipe:1", "-f", "null", "-"],
        capture_output=True, check=True, text=True,
    )
    assert all(x in result.stderr for x in ("Video: h264", "1920x1080", fps))
    assert int(re.findall(r"^frame=(\d+)", result.stdout, re.M)[-1]) == expected
    print(path.name, expected, "decoded frames")


def verify():
    with zipfile.ZipFile(PPT) as z:
        assert z.testzip() is None

        def texts(kind):
            folder = f"ppt/{kind}s/{kind}"
            assert len([f for f in z.namelist() if re.fullmatch(folder + r"\d+\.xml", f)]) == 12
            for i in range(1, 13):
                xml = ET.fromstring(z.read(f"{folder}{i}.xml"))
                yield " ".join(el.text or "" for el in xml.iter() if el.tag.endswith("}t"))

        slides = list(texts("slide"))
        notes = list(texts("notesSlide"))
        assert all(len(t) > 50 for t in notes)
        assert "contact.mp4" in notes[9] and "24 fps" in slides[10]
    with pymupdf.open(PDF) as doc:
        assert len(doc) == 8
        assert all(abs(p.rect.width-595) < 2 and abs(p.rect.height-842) < 2 for p in doc)
        body = "\n".join(p.get_text() for p in doc)
        assert "Table 4." in doc[5].get_text()
        assert all(f"Table {i}." in doc[6].get_text() for i in (5, 6, 7))
        assert "13. Lin" in body and "OmniHuman" in body and "OpenAI Codex" in body

    guide = GUIDE.read_text(encoding="utf8")
    times = re.findall(r"^\| \d+ \| (\d+):(\d+) ", guide, re.M)
    assert len(times) == 12 and sum(int(m)*60 + int(s) for m, s in times) == 550

    def require(numbers, *texts):
        for number in numbers:
            assert all(number in t for t in texts), number

    for path, where, key, count in [
        (STUDY / "surface.csv", {}, "sole_mm_per_pair", 80),
        (EXT / "rescore.csv", {"band_mm": "20"}, "sole_mm", 165),
    ]:
        means = []
        for method in ("ankle", "roll"):
            rows = records(path, motion="walk", method=method, **where)
            assert len(rows) == 6 and sum(int(r["pairs"]) for r in rows) == count
            means.append(average(rows, key))
        x, y = means
        require([f"{(1-y/x)*100:.1f}%", str(count)], slides[9], body, guide)
        means_text = [f"{x:.2f}", f"{y:.2f}"]
        require(means_text, body)
        if count == 80:
            require(means_text, slides[9])

    for method in ("0", "fit"):
        rows = records(EXT / "release.csv", release=method)
        assert len(rows) == 6
        require([f"{average(rows, 'knee_rms'):.2f}", f"{average(rows, 'ee_fraction'):.3%}"],
                slides[10], body, guide)
    arms = records(EXT / "arms.csv")
    assert len(arms) == 12 and sum(int(r["frames"]) for r in arms) == 249
    peak = max(float(r["max_hand_mm"]) for r in arms)
    assert peak <= 40
    require([f"{average(arms, k):.2f}" for k in ("skin_before_mm", "skin_after_mm")],
            slides[11], body, guide)
    require([f"{peak:.2f}"], slides[11], body)
    assert FILM.name in LAB.read_text(encoding="utf8")
    decode(MOVIE, 480)
    decode(FILM, 1440)
    decode(PORTFOLIO / "portfolio_demo.mp4", 593, "30 fps")
    print("PASS 12 slides with notes, 550 s, 8 A4 pages, E5-E8")


def package(target):
    # Keep the two files referenced by the live demo together at the root.
    files = [GUIDE, PPT, PDF, MOVIE, FILM, LAB, STUDY / "comparison.jpg",
             STUDY / "findings.png", EXT / "knee.jpg", EXT / "windows.png",
             STUDY / "probe/CS440_Contact_Lab.html", STUDY / "probe/CS440_Knee.png",
             PORTFOLIO / "portfolio_demo.mp4", PORTFOLIO / "poster_cartwheel.png",
             PORTFOLIO / "poster_salsa.png", PORTFOLIO / "poster_dual.png",
             PORTFOLIO / "collision_highlight.png", PORTFOLIO / "collision_clean_case.png"]
    entries = {p.name: p for p in files}
    entries.update({f"data/{p.name}": p for p in (STUDY / "surface.csv", STUDY / "pairs.csv")})
    for folder in (EXT, STUDY / "probe"):
        for p in sorted(folder.glob("*.csv")):
            entries[f"data/{folder.name}/{p.name}"] = p
    start = """CS440 · Group 23 · 12 月 18 日答辩
请先解压整个目录。现场无需网络，也无需安装 Blender。
1. 先读 defense_guide.md。打开 CS440_Defense.pptx，另开 contact.mp4 并暂停在开头。
2. 第 10 页切到 contact.mp4，全屏播放 20 秒，然后回到 PPT。视频未嵌入。
3. 追问时打开 CS440_Lab.html 或播放 60 秒 showcase.mp4，请保持这两个文件同目录。
4. 无法播放时看 comparison.jpg、findings.png、knee.jpg、windows.png。
5. 查看报告 cs440_final_report.pdf 第 6–7 页及 data 下的数据。源文件与复现记录见 xx.md。
6. CS440_Contact_Lab.html 用于五档补偿对比。cs440_qa_prep.md 有更多英文追问。
7. 作品集短片 portfolio_demo.mp4（19.8 秒，1080p/30 fps）含 Q 版同步、标准 vs Q 版同框、穿模多帧序列与干净案例；静帧见 poster_*.png、collision_highlight.png 与 collision_clean_case.png。
本包包含离线演示和数据，复现完整流程需另取仓库。文档中的 GitHub 链接需联网。
"""
    docs = [ROOT / "xx.md", DOC / "xx-contact.md", DOC / "cs440_qa_prep.md"]
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        z.writestr("START_HERE.txt", start.encode("utf-8-sig"))
        for name, item in entries.items():
            z.write(item, name)
        for p in docs:
            def absolute_link(match):
                rel = (p.parent / match[1]).resolve().relative_to(ROOT)
                return "](" + BRANCH + rel.as_posix() + ")"

            md = re.sub(r"\]\((?!https?://|#)([^)]+)\)", absolute_link, p.read_text(encoding="utf8"))
            z.writestr(p.name, md)
    with zipfile.ZipFile(target) as z:
        assert len(set(z.namelist())) == len(entries) + 1 + len(docs)
        assert z.testzip() is None
        print("Verified", target, len(z.namelist()), "files")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable validation.")
    verify()
    if len(sys.argv) > 1:
        package(Path(sys.argv[1]))

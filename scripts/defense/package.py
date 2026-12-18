"""Verify E1-E12 and build an offline defense ZIP or a two-file submission."""
import argparse
import base64
import csv
import hashlib
import json
import re
import subprocess
import sys
import tempfile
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
    subprocess.run([sys.executable, str(ROOT/'tests/defense_deck.py')], check=True)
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
        assert "contact.mp4" in notes[6] and "24 fps" in slides[8]
        with pymupdf.open(DOC/'CS440_Slides.pdf') as backup:
            assert len(backup) == 12
            for i, page in enumerate(backup, 1):
                assert abs(page.rect.width / page.rect.height - 16/9) < .001
                content = ''.join(page.get_text().split())
                slide = ET.fromstring(z.read(f"ppt/slides/slide{i}.xml"))
                for e in slide.iter():
                    if e.tag.endswith('}t') and e.text:
                        assert ''.join(e.text.split()) in content, (i,e.text)
    with pymupdf.open(PDF) as doc:
        assert len(doc) == 8
        assert all(abs(p.rect.width-595) < 2 and abs(p.rect.height-842) < 2 for p in doc)
        body = "\n".join(p.get_text() for p in doc)
        assert "Table 4." in doc[5].get_text()
        assert all(f"Table {i}." in doc[6].get_text() for i in (5, 6, 7))
        assert "13. Lin" in body and "OmniHuman" in body and "OpenAI Codex" in body

    guide = GUIDE.read_text(encoding="utf8")
    roles = re.findall(r"\*\*(?:Wang Ruifan|Luo Weicheng)\s+(\d+):(\d+)–(\d+):(\d+)\*\*", guide)
    assert len(roles) == 12 and int(roles[-1][2]) * 60 + int(roles[-1][3]) == 567

    def require(numbers, *texts):
        for number in numbers:
            assert all(number in t for t in texts), number

    for i, numbers in [
        (5, ['0.210','0.786']),
        (8, ['84.6%', '5.8%', '7.87','1.21','24.41','23.01']),
        (9, ['94.4%', '94.6%']),
        (10,['114','81','39.83','107.04']),
        (11,['51.43','30/121','38/121','29/121']),
        (12,['71','94','5.50','0.87','39.47','41.00']),
    ]:
        # Chart labels are separate from text runs. Check the saved chart and projected PDF.
        with pymupdf.open(DOC/'CS440_Slides.pdf') as backup:
            require(numbers,backup[i-1].get_text(),body,guide)
    require(['19.35','32.45'], notes[4],body,guide)
    for path, where, key, count in [
        (STUDY / "surface.csv", {}, "sole_mm_per_pair", 80),
        (EXT / "rescore.csv", {"band_mm": "20"}, "sole_mm", 165),
    ]:
        means = []
        for method in ("ankle", "roll"):
            rows=records(path,motion="walk",method=method,**where)
            assert len(rows)==6 and sum(int(r["pairs"]) for r in rows)==count
            means.append(average(rows,key))
        x,y=means
        require([f"{(1-y/x)*100:.1f}%",str(count),f"{x:.2f}",f"{y:.2f}"],slides[7],body,guide)
    for method in ("0", "fit"):
        rows = records(EXT / "release.csv", release=method)
        assert len(rows) == 6
        require([f"{average(rows, 'knee_rms'):.2f}", f"{average(rows, 'ee_fraction'):.3%}"],
                slides[8], body, guide)
    arms = records(EXT / "arms.csv")
    assert len(arms) == 12 and sum(int(r["frames"]) for r in arms) == 249
    peak = max(float(r["max_hand_mm"]) for r in arms)
    assert peak <= 40
    require([f"{average(arms, k):.2f}" for k in ("skin_before_mm", "skin_after_mm")],
            slides[9], body, guide)
    require([f"{peak:.2f}"], slides[9], body)
    assert FILM.name in LAB.read_text(encoding="utf8")
    require(['11.074','0.032','6.058','1.0722'],notes[4],body,guide)
    require(['3,807'],slides[1],body,guide)
    field=(STUDY/'CS440_Field.html').read_text(encoding='utf8')
    template=(ROOT/'scripts/defense/field.html').read_text(encoding='utf8')
    payload=re.search(r'const dataset=(\{.*\});\n',field)[1]
    assert template.replace('__PROFILES__',payload)==field
    profiles=json.loads(payload)
    assert list(map(len,profiles['obs'].values()))==[24,13,48]
    assert len(profiles['comp'])==6 and all(len(a)==len(b) for a,b in profiles['comp'].values())
    assert sum(len(a) for a,b in profiles['comp'].values())==147
    decode(MOVIE, 480)
    decode(FILM, 1440)
    decode(STUDY / "transfer.mp4", 210, "30 fps")
    with pymupdf.open(DOC/'CS440_QA.pdf') as pdf:
        assert len(pdf)==6
        for page,q in zip(pdf,json.loads((DOC/'questions.json').read_text(encoding='utf8')),strict=True):
            assert ''.join(q[0].split()) in ''.join(page.get_text().split())
    samples=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),'-v','error','-xerror','-i',
        STUDY/'rehearsal.mp3','-ac','1','-ar','8000','-f','s16le','-'])
    assert abs(len(samples)/16000-550)<.08
    print("PASS 12 slides with notes, 567 s, 8 A4 pages, E1-E12")


def opening():
    return (STUDY/"transfer.mp4").read_bytes()


def prompts():
    text=Path(__file__).with_name('prompter.html').read_text(encoding='utf8')
    for key,name in [('__TALK__','talk'),('__QA__','questions')]:
        assert text.count(key)==1
        text=text.replace(key,json.dumps(json.loads((DOC/(name+'.json')).read_text(encoding='utf8'))).replace('</','<\\/'))
    return text.encode('utf8')


def stage(clip):
    def embed(mime,raw):
        return 'data:'+mime+';base64,'+base64.b64encode(raw).decode('ascii')
    with pymupdf.open(DOC/'CS440_Slides.pdf') as pdf:
        assert len(pdf)==12
        slides=[embed('image/jpeg',page.get_pixmap(matrix=pymupdf.Matrix(2,2)).tobytes('jpg',jpg_quality=94)) for page in pdf]
    films={2:embed('video/mp4',clip),7:embed('video/mp4',MOVIE.read_bytes())}
    loops={}
    with pymupdf.open(DOC/'CS440_Slides.pdf') as pdf, zipfile.ZipFile(PPT) as z:
        for i,page in enumerate(pdf,1):
            for rel in ET.fromstring(z.read(f'ppt/slides/_rels/slide{i}.xml.rels')):
                path=rel.get('Target')
                if path.endswith('.gif'):
                    pic,=page.get_image_info()
                    x,y,x1,y1=pic['bbox']
                    w,h=page.rect.width,page.rect.height
                    loops[i]=[100*x/w,100*y/h,100*(x1-x)/w,100*(y1-y)/h,embed('image/gif',z.read('ppt/media/'+Path(path).name))]
    assert sorted(loops)==[1,2,3,4,6,9,10,11]
    src=Path(__file__).with_name('stage.html').read_text(encoding='utf8')
    assert src.count('__SLIDES__')==src.count('__FILMS__')==1
    return src.replace('__LOOPS__',json.dumps(loops)).replace('__SLIDES__',json.dumps(slides)).replace('__FILMS__',json.dumps(films)).encode('utf8')


def package(target):
    # Keep the two files referenced by the live demo together at the root.
    files = [STUDY/"CS440_Field.html", GUIDE, PPT, DOC/"CS440_Slides.pdf", PDF, MOVIE, FILM, LAB, STUDY / "comparison.jpg",
             STUDY / "findings.png", EXT / "knee.jpg", EXT / "windows.png",
             STUDY / "probe/CS440_Contact_Lab.html", STUDY / "probe/CS440_Knee.png",
             PORTFOLIO / "source_target.jpg"]
    files.extend([DOC / "rehearsal_checklist.md", DOC / "asset_provenance.md",
                  DOC / "closeout.md", ROOT / "review/CS440_Window_Check.html"])
    files.extend([DOC/'CS440_QA.pptx',DOC/'CS440_QA.pdf',STUDY/'rehearsal.mp3',STUDY/'rehearsal.srt'])
    entries = {p.name: p for p in files}
    for i in range(1,5):
        name = f"real_e{i}.csv"
        entries[f"data/baseline/{name}"] = ROOT / "results/csv" / name
    for name in ("e1_coverage", "e4_frozen", "overlap", "surface_check", "replay_deltas", "demo_check"):
        entries[f"data/audit/{name}.csv"] = ROOT / "review/evidence" / f"{name}.csv"
    for name in ("e1_fixed", "sensitivity", "arm_path", "flight_frames", "flight_transfer", "mesh_guard", "holdout", "avatars", "shoe_A", "shoe_B", "shoe_C"):
        entries[f"data/checks/{name}.csv"] = STUDY / "checks" / f"{name}.csv"
    for name in ("checks.json", "segments.csv", "pairs.csv"):
        entries[f"data/checks/geometry/{name}"] = STUDY / "checks/geometry" / name
    entries.update({f"data/{p.name}": p for p in (STUDY / "surface.csv", STUDY / "pairs.csv")})
    # List public measurements explicitly. Local observer exports must stay local.
    evidence = {
        EXT: ("arm_frames", "arm_frames_wide", "arms", "arms_pose", "arms_wide",
              "flight", "legs", "phase_counts", "phases", "release", "rescore"),
        STUDY / "probe": ("probe_cases", "probe_knees", "probe_leg", "probe_pairs"),
    }
    for folder, stems in evidence.items():
        for stem in stems:
            entries[f"data/{folder.name}/{stem}.csv"] = folder / f"{stem}.csv"
    start = """CS440  Group 23  动态答辩
完整解压后双击 CS440_Stage.html。单文件可断网放映，内置 8 个动图与两段静音视频。
第 2 页 0:25 空格播放 7 秒，第 7 页 4:35 空格播放 20 秒。播完停在原页，再按一次空格翻页。
左右键直接翻页，V 重播，S 半速，空格暂停，逗号和句号逐帧看，F 全屏，H 查看帮助。
Wang 讲 1–5 页，3:35 交给 Luo，9:10 结束。两个播放时间均已计入。
备用路线为 CS440_Defense.pptx 放映模式，动图内置，transfer.mp4 和 contact.mp4 需另开。静态备用 CS440_Slides.pdf。
第二台设备打开 CS440_Prompter.html，保持 rehearsal.mp3 同目录。默认静音，Q 显示双语问答，R 遮稿。合成配音仅供练习。
追问用 CS440_QA.pptx 或同名 PDF。CS440_Lab.html 和 showcase.mp4 保持同目录。
用 CS440_Field.html 收集真人标注、盲评、彩排和投影记录。个人 JSON 仅本地保存。
数据在 data 目录，manifest.json 记录校验值。课程交接另用两文件提交包。此离线包供组内使用。
"""
    docs = [ROOT / "xx.md", DOC / "xx-contact.md", DOC / "cs440_qa_prep.md", DOC / "validation.md"]
    entries.update({p.name:p for p in docs})
    lookup = {p.resolve(): name for name, p in entries.items()}
    assert len(lookup) == len(entries)
    lookup[(STUDY / "transfer.mp4").resolve()] = "transfer.mp4"
    assert all(p.is_file() for p in entries.values())
    clip = opening()
    payload = {"CS440_Prompter.html":prompts(),"START_HERE.txt": start.encode("utf-8-sig"), "CS440_Stage.html": stage(clip),
               "transfer.mp4": clip}
    for name, p in entries.items():
        if p.suffix == '.md':
            def link(match):
                path, _, fragment = match[1].partition('#')
                dest = (p.parent / path).resolve()
                url = lookup.get(dest) or BRANCH + dest.relative_to(ROOT).as_posix()
                return "](" + url + ("#" + fragment if fragment else "") + ")"
            md = re.sub(r"\]\((?!https?://|#)([^)]+)\)", link, p.read_text(encoding="utf8"))
            payload[name] = md.encode("utf8")
        else:
            payload[name] = p.read_bytes()
    manifest = dict(file_count=len(payload)+1, presentation_seconds=550, handover_seconds=215,
                    sha256={n:hashlib.sha256(data).hexdigest() for n,data in payload.items()})
    payload["manifest.json"] = json.dumps(manifest, indent=2, sort_keys=True).encode("utf8")
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in payload.items():
            z.writestr(name, data)
    with zipfile.ZipFile(target) as z:
        m = json.loads(z.read('manifest.json'))
        assert len(z.namelist()) == len(set(z.namelist())) == m['file_count']
        assert set(z.namelist()) == set(m["sha256"]) | {"manifest.json"}
        assert all(hashlib.sha256(z.read(n)).hexdigest()==h for n,h in m['sha256'].items())
        assert all(Path(n).suffix.lower() not in {'.glb','.fbx','.vrm','.blend','.npy','.npz'} for n in z.namelist())
        assert z.testzip() is None
        assert not {"portfolio_demo.mp4", "avatar_trio.jpg"}.intersection(z.namelist())
        playback = z.read("CS440_Stage.html")
        assert playback.count(b'data:image/gif;base64,')==8 and b'__LOOPS__' not in playback
        assert b'__TALK__' not in z.read('CS440_Prompter.html')
        for film in ("transfer.mp4", "contact.mp4"):
            assert base64.b64encode(z.read(film)) in playback
        return len(z.namelist())


def submission(target):
    """One copy of the current slides and the A4 report. No other files."""
    files = (PPT, PDF)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for path in files:
            z.write(path, arcname=path.name)
    with zipfile.ZipFile(target) as z:
        assert z.namelist() == [p.name for p in files]
        assert all(z.read(p.name) == p.read_bytes() for p in files)
        return len(files)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", nargs="?", type=Path, help="Output .zip. Omit to verify only.")
    parser.add_argument("--submission", action="store_true", help="Include only the PPTX and A4 PDF.")
    args = parser.parse_args()
    target = args.target
    if not __debug__:
        parser.error("Run without -O to enable validation.")
    if args.submission and target is None:
        parser.error("--submission requires a ZIP destination")
    if target is not None:
        if target.suffix.lower() != ".zip" or target.is_dir() or target.is_symlink():
            parser.error("Choose a regular .zip file, for example dist/CS440_Defense.zip")
        if target.exists():
            if not zipfile.is_zipfile(target):
                parser.error("Destination is not a ZIP. Choose a new file.")
            with zipfile.ZipFile(target) as old:
                members = set(old.namelist())
                matches = members == {PPT.name, PDF.name} if args.submission else (
                    {PPT.name, PDF.name, "manifest.json", "CS440_Stage.html"} <= members)
            if not matches:
                parser.error("The existing archive has a different purpose. Choose a new file.")
    verify()
    if target is None:
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    # Validate the new file before replacing a previously verified package.
    with tempfile.TemporaryDirectory(dir=target.parent) as folder:
        candidate = Path(folder) / target.name
        count = (submission if args.submission else package)(candidate)
        candidate.replace(target)
    print("Verified", target, count, "files")


if __name__ == "__main__":
    main()

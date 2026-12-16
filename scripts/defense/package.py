"""Check the audience-facing files and build a self-contained offline ZIP."""
import csv
import re
import sys
import subprocess
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import imageio_ffmpeg
import pymupdf

ROOT=Path(__file__).resolve().parents[2]
DOC=ROOT/'docs'
STUDY=ROOT/'results/defense'
PPT=DOC/'CS440_Defense.pptx'
PDF=DOC/'cs440_final_report.pdf'
GUIDE=DOC/'defense_guide.md'
MOVIE=STUDY/'contact.mp4'


def verify():
    with zipfile.ZipFile(PPT) as z:
        assert z.testzip() is None
        def texts(kind):
            for i in range(1,13):
                xml=ET.fromstring(z.read(f'ppt/{kind}s/{kind}{i}.xml'))
                yield ' '.join(el.text or '' for el in xml.iter() if el.tag.endswith('}t'))
        slides=list(texts('slide'))
        notes=list(texts('notesSlide'))
        assert all(len(t)>50 for t in notes)
        assert 'contact.mp4' in notes[9] and '24 fps' in slides[10]
    with pymupdf.open(PDF) as doc:
        assert all(abs(p.rect.width-595)<2 and abs(p.rect.height-842)<2 for p in doc)
        body='\n'.join(p.get_text() for p in doc)
        assert 'Table 4.' in body and 'OmniHuman' in body and 'OpenAI Codex' in body
        print('A4 pages',len(doc))
    with (STUDY/'surface.csv').open(encoding='utf8') as f:
        walks=[r for r in csv.DictReader(f) if r['motion']=='walk']
    def avg(method):
        return sum(float(r['sole_mm_per_pair']) for r in walks if r['method']==method)/6
    x,y=avg('ankle'),avg('roll')
    for number in [f'{x:.2f}',f'{y:.2f}',f'{(1-y/x)*100:.1f}%']:
        assert all(number in t for t in [slides[9],body,GUIDE.read_text(encoding='utf8')]),number
    times=re.findall(r'^\| \d+ \| (\d+):(\d+) ',GUIDE.read_text(encoding='utf8'),re.M)
    assert len(times)==12 and sum(int(m)*60+int(s) for m,s in times)==550
    result=subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-xerror','-i',str(MOVIE),
                           '-progress','pipe:1','-f','null','-'],capture_output=True,check=True,text=True)
    assert '1920x1080' in result.stderr and '24 fps' in result.stderr
    assert re.findall(r'^frame=(\d+)',result.stdout,re.M)[-1]=='480'
    print('PASS 12 slides with notes, 550 s, E5, 480 decoded frames')


if __name__=='__main__':
    verify()
    if len(sys.argv)>1:
        target=Path(sys.argv[1])
        files=[GUIDE,PPT,MOVIE,PDF,STUDY/'comparison.jpg',STUDY/'findings.png',
               STUDY/'surface.csv',STUDY/'pairs.csv',ROOT/'xx.md']
        with zipfile.ZipFile(target,'w',compression=zipfile.ZIP_DEFLATED) as z:
            for item in files:
                z.write(item,item.name)
        with zipfile.ZipFile(target) as z:
            assert len(z.namelist())==len(files) and z.testzip() is None
        print('Verified',target)

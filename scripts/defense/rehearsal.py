"""Render a 550 s rehearsal from the WPS projection copy and embedded GIFs.
Run after the package checks. MP4 stays in dist, outside the course submission.
"""
from pathlib import Path
import json, tempfile, subprocess, zipfile, re
import pymupdf, imageio_ffmpeg
from xml.etree import ElementTree as ET

root=Path(__file__).resolve().parents[2]
doc=root/'docs'
media=root/'results/defense'
def movies():
    with zipfile.ZipFile(doc/'CS440_Defense.pptx') as z:
        for n in range(1,13):
            rel=ET.fromstring(z.read(f'ppt/slides/_rels/slide{n}.xml.rels'))
            for r in rel:
                if r.get('Target').endswith('.gif'):
                    yield n,z.read('ppt/media/'+r.get('Target').split('/')[-1])
def encode():
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    def run(*args):
        subprocess.run([ff,'-nostdin','-hide_banner','-loglevel','error','-y',*args],check=True)
    dest=root/'dist'
    dest.mkdir(exist_ok=True)
    output=dest/'CS440_Rehearsal.mp4'
    talk=json.loads((doc/'talk.json').read_text(encoding='utf8'))
    films={2:('transfer',5,7),7:('contact',15,20)}
    assert len(talk)==12 and sum(t[1] for t in talk)==550
    with tempfile.TemporaryDirectory() as tmp, pymupdf.open(doc/'CS440_Slides.pdf') as pdf:
        gifs=dict(movies())
        folder=Path(tmp)
        parts=[]
        for n,(_,seconds,*_) in enumerate(talk,1):
            page=pdf[n-1]
            still=folder/'slide.png'
            page.get_pixmap(matrix=pymupdf.Matrix(1280/page.rect.width,720/page.rect.height)).save(str(still))
            tail=['-an','-c:v','libx264','-threads','5','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-video_track_timescale','30000']
            def add(seg):
                path=folder/f'{len(parts):02d}.mp4'
                parts.append("file '"+path.name+"'")
                run(*seg,*tail,path)
            def slide(d):
                args=['-loop','1','-framerate','30','-i',still]
                if n in gifs:
                    gif=folder/'pose.gif'
                    gif.write_bytes(gifs[n])
                    x,y,x1,y1=[round(v*4/3) for v in page.get_image_info()[0]['bbox']]
                    args+=['-ignore_loop','1','-i',gif,'-filter_complex',
                        f'[0:v]scale=1280:720,setsar=1[base];[1:v]scale={x1-x}:{y1-y}[art];[base][art]overlay={x}:{y}:eof_action=repeat,format=yuv420p']
                else:args+=['-vf','scale=1280:720,setsar=1']
                add([*args,'-frames:v',str(d*30)])
            if n in films:
                f,start,d=films[n]
                slide(start)
                add(['-i',media/(f+'.mp4'),'-vf','fps=30,scale=1280:720,setsar=1','-frames:v',str(d*30)])
                slide(seconds-start-d)
            else:slide(seconds)
            print(n,seconds,flush=True)
        (folder/'list').write_text('\n'.join(parts)+'\n')
        run('-f','concat','-safe','0','-i',folder/'list','-i',media/'rehearsal.mp3','-i',media/'rehearsal.srt',
            '-map','0:v','-map','1:a','-map','2:s','-c:v','copy','-c:a','aac','-b:a','112k','-c:s','mov_text',
            '-metadata:s:s:0','language=eng','-metadata','title=CS440 | Group 23 | Synthetic voice rehearsal',
            '-movflags','+faststart','-t','550',folder/'full.mp4')
        stats=subprocess.check_output([ff,'-loglevel','error','-xerror','-i',folder/'full.mp4','-progress','pipe:1','-f','null','-'],text=True)
        assert int(re.findall(r'^frame=(\d+)',stats,re.M)[-1])==16500
        output.write_bytes((folder/'full.mp4').read_bytes())
        print('Decoded 16500 frames at 30 fps',output.stat().st_size)
if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--extract', type=Path, help='Extract the eight GIFs instead of rendering a video')
    args = parser.parse_args()
    if args.extract is None:
        encode()
    else:
        clips = dict(movies())
        assert set(clips) == {1, 2, 3, 4, 6, 9, 10, 11}
        args.extract.mkdir(exist_ok=False, parents=True)
        for page, data in clips.items():
            (args.extract/f'{page}.gif').write_bytes(data)

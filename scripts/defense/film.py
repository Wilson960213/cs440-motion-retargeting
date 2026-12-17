"""Composite the measured animation into a silent, offline H.264 presentation."""
import csv
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from statistics import mean

import imageio_ffmpeg
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'results/defense'
RENDERS=Path(sys.argv[1])
W,H=1920,1080
BG='#09121F'
WHITE='#F1F6FC'
MUTE='#A8BED4'
LINE='#2C4156'
ORANGE,BLUE,GREEN='#FFA580','#6CD5FF','#66F2C7'
METHODS=['raw','ankle','roll']
COLORS=[ORANGE,BLUE,GREEN]
LABELS=['Uncorrected','Fixed ankle','Rolling anchor']

def read(name):
    with (OUT/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f))

rows=[r for r in read('surface.csv') if r['motion']=='walk']
def value(method,rig='Xbot',prop='chibi',field='sole_mm_per_pair'):
    return float(next(r[field] for r in rows if (r['method'],r['rig'],r['proportion'])==(method,rig,prop)))

def avg(method,field='sole_mm_per_pair'):
    return mean(float(r[field]) for r in rows if r['method']==method)

pairs={(r['method'],int(r['frame_index'])):r for r in read('pairs.csv')
       if (r['motion'],r['rig'],r['proportion'])==('walk','Xbot','chibi')}

@lru_cache(None)
def font(n,bold):
    return ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf',n)

def label(d,x,y,s,n,color=WHITE,bold=False,anchor='lm'):
    face=font(n,bold)
    box=d.textbbox((x,y),s,font=face,anchor=anchor)
    assert box[0]>=0 and box[2]<W and box[1]>=0 and box[3]<H,(s,box)
    d.text((x,y),s,font=face,fill=color,anchor=anchor)

@lru_cache(24)
def still(i):
    with Image.open(RENDERS/f'full_{i+1:02d}.png') as im:
        return im.convert('RGB')

def overview(i,rate):
    im=still(i).resize((W,H),Image.Resampling.LANCZOS)
    d=ImageDraw.Draw(im)
    label(d,60,49,'CS440    /    MOTION RETARGETING                                      XBOT    /    SHORT-LEG WALK',26,MUTE,True)
    label(d,1860,49,f'{rate}     /     {i+1:02d} of 24',26,MUTE,True,'rm')
    d.line((60,87,1860,87),fill=LINE,width=2)
    d.rectangle((0,916,W,H),fill=BG)
    for col,(method,color,title) in enumerate(zip(METHODS,COLORS,LABELS)):
        x=320+640*col
        label(d,x,148,title,45,color,True,'mm')
        label(d,x,970,f'{value(method):.2f} mm',48,color,True,'mm')
    label(d,960,1034,'Mean sole drift per detected support pair    /    8 pairs    /    identical source frames',29,WHITE,False,'mm')
    return im

def close(i):
    im=Image.new('RGB',(W,H),BG)
    d=ImageDraw.Draw(im)
    label(d,60,62,'Why does the sole slide when the ankle stays fixed?',59,WHITE,True)
    label(d,60,140,'A foot rotates around the ankle. A small ankle adjustment can keep the sole steadier.',34,MUTE)
    label(d,1860,65,f'LEFT FOOT    /    {i:02d} to {i+1:02d}',26,GREEN,True,'rm')
    for j,(method,color) in enumerate(zip(METHODS[1:],COLORS[1:])):
        left=60+j*924
        center=left+438
        x=960+960*j+480
        crop=still(i).crop((x-365,925,x+365,1375))
        im.paste(crop.resize((876,540),Image.Resampling.LANCZOS),(left,208))
        d.rectangle((left,208,left+876,276),fill='#132638')
        label(d,center,242,LABELS[1+j],37,color,True,'mm')
        p=pairs[method,i]
        for k,(name,field) in enumerate([('Ankle','ankle_mm'),('Sole','drift_mm')]):
            y=815+88*k
            mm=float(p[field])
            label(d,left+4,y,name,32,WHITE,True)
            d.rectangle((left+135,y-10,left+655,y+10),fill=LINE)
            d.rectangle((left+135,y-10,left+135+520*mm/15,y+10),fill=color)
            label(d,left+868,y,f'{mm:.2f} mm',34,color,True,'rm')
    label(d,60,1018,'Horizontal displacement between consecutive frames. Both plots use a 0 to 15 mm scale.',30,MUTE)
    return im

def findings():
    im=Image.new('RGB',(W,H),BG)
    d=ImageDraw.Draw(im)
    label(d,66,62,'E5    /    WALKING                                     2 RIGS     ×     3 PROPORTIONS                                      80 SUPPORT PAIRS',25,MUTE,True)
    label(d,64,155,'Sole drift fell in all six walking cases',62,WHITE,True)
    label(d,68,241,'Each bar shows mean horizontal drift in millimetres per detected support pair.',33,MUTE)
    for j,(method,color) in enumerate(zip(METHODS[1:],COLORS[1:])):
        x=1245+315*j
        label(d,x,342,LABELS[j+1],32,color,True,'mm')
    for j,(rig,prop) in enumerate((a,b) for a in ('Xbot','Soldier') for b in ('standard','chibi','longleg')):
        y=419+72*j
        label(d,68,y,rig,32,WHITE,True)
        label(d,257,y,prop,30,MUTE)
        for k,(method,color) in enumerate(zip(METHODS[1:],COLORS[1:])):
            val=value(method,rig,prop)
            top=y-19+k*21
            d.rectangle((465,top,465+val*37,top+14),fill=color)
            label(d,1245+k*315,y,f'{val:.2f}',33,color,True,'mm')
    d.line((65,827,1855,827),fill=LINE,width=2)
    label(d,68,880,'Equal-weight mean',36,WHITE,True)
    for j,(method,color) in enumerate(zip(METHODS[1:],COLORS[1:])):
        label(d,1245+315*j,880,f'{avg(method):.2f} mm',42,color,True,'mm')
    label(d,68,972,'The ankle moves more. Neighbouring skin vertices share weights, so this is a contact proxy.',31,MUTE)
    label(d,68,1024,'Running is excluded here. Only five running pairs were measurable across both rigs.',31,MUTE)
    return im

def main():
    poster=overview(7,'0.25x')
    poster.save(OUT/'comparison.jpg',quality=96,subsampling=0)
    findings().save(OUT/'findings.png')
    close(7).save(RENDERS/'close.png')
    if '--stills' in sys.argv: return
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y','-f','rawvideo',
         '-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','-','-an','-c:v','libx264',
         '-threads','6','-preset','medium','-crf','15','-pix_fmt','yuv420p','-movflags','+faststart',str(OUT/'contact.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        def send(im,n):
            frame=im.tobytes()
            for _ in range(n): proc.stdin.write(frame)
        for i in range(24): send(overview(i,'1x'),1)
        for i in range(24): send(overview(i,'0.25x'),4)
        for i in range(6,10): send(close(i),36)
        send(findings(),24*7)
        send(poster,24*2)
        proc.stdin.close()
        assert proc.wait()==0
    print('20 s / 480 frames')
if __name__=='__main__':
    main()

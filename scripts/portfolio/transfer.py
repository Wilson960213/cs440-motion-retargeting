"""15 s live-narrated film. Input joints are sampled directly from the Mixamo animation.
Only final renders, no reusable animation tracks or rig files, go into the release."""
from pathlib import Path
import argparse
import subprocess
import sys
import json
import bpy  # loads mathutils
import imageio_ffmpeg
from PIL import Image,ImageDraw
from compose import font
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.io.mixamo_glb import MixamoClip
DEST=ROOT/'results/portfolio'
W,H=1920,1080
WHITE='#f4f9ff'
CYAN='#62eace'
PALE='#afd0ea'
BG='#0b192c'


def text(d,x,y,t,size,color=WHITE,align='mm',bold=True):
    opts=dict(anchor=align,font=font(size,bold))
    a,b,c,e=d.textbbox((x,y),t,**opts)
    assert 0<=a<c<W and 0<=b<e<H,(t,a,b,c,e)
    d.text((x,y),t,fill=color,**opts)


def draw_source(d,pose):
    def pos(name):
        x,y,z=pose[name]
        return (round(418-453*x),round(953-453*(z-.092*y)))
    d.line((119,955,841,955),fill='#406384',width=2)
    chains=[('Hips Spine Spine1 Spine2 Neck Head'.split(),WHITE)]
    for side,col in [('Right','#7eaaff'),('Left',CYAN)]:
        chains.extend([(['Spine2']+[side+n for n in ('Shoulder','Arm','ForeArm','Hand')],col),
                       (['Hips']+[side+n for n in ('UpLeg','Leg','Foot','ToeBase')],col)])
    for chain,col in chains:
        p=[pos(n) for n in chain]
        d.line(p,fill=col,width=9,joint='curve')
        for x,y in p:
            d.ellipse((x-10,y-10,x+10,y+10),fill=BG,outline=col,width=5)
    x,y=pos('Head')
    d.ellipse((x-42,y-82,x+42,y+3),fill='#1f3e55',outline=WHITE,width=5)


def compose(root,stills):
    clip=MixamoClip(str(ROOT/'assets/motions/mixamo_glb/Salsa_Dancing.glb'),30,project_source=True)
    salsa=sorted((root/'salsa/frames').glob('f_*.png'))
    assert len(salsa)==121
    seq=[('input','Salsa',30,120),('dances','Salsa',30,120),
         ('salsa','Salsa',15,90),('hook','Second dance',18,120)]
    n=0
    for part,title,first,count in seq:
        for i in range(first,first+count):
            n+=1
            if stills and i not in [30,60,70,88,92,105]:
                continue
            source='solo' if part=='input' else part
            f=salsa[i] if part=='salsa' else root/source/f'{i:04d}.png'
            with Image.open(f) as frame:
                im=frame.convert('RGB')
            assert im.size==((960 if part=='input' else W),H)
            if part=='input':
                out=Image.new('RGB',(W,H),BG)
                out.paste(im,(960,0))
                im=out
            d=ImageDraw.Draw(im)
            if part=='input':
                draw_source(d,clip.source_joints[i])
                if i==92:
                    # The deck labels each half separately, outside the motion image.
                    im.save(DEST/'source_target.jpg',quality=96,subsampling=0)
                text(d,480,46,'Mixamo motion',44,CYAN)
                text(d,1440,46,'VRoid avatar',44)
                text(d,480,98,'Salsa    /    22 mapped joints',27,PALE)
                text(d,1440,98,'Avatar A    /    Original',27)
            elif part=='salsa':
                text(d,76,80,'Same salsa, another avatar',48,WHITE,'lm')
                text(d,78,147,'Avatar B    /    Original',34,CYAN,'lm')
            else:
                text(d,73,72,'One avatar, three proportions',46,WHITE,'lm')
                text(d,1847,72,title,39,CYAN,'rm')
                for x,label in zip((405,960,1515),('Original','Mini','Chibi')):
                    text(d,x,1038,label,32,WHITE)
                if part=='dances' and i==70:
                    im.save(DEST/'archive/avatar_trio.jpg',quality=96,subsampling=0)
            d.rectangle((0,1074,round(1919*n/450),1079),fill=CYAN)
            if stills:
                im.thumbnail((768,432))
                im.save(root/f'{part}_{i}.jpg')
            else:
                yield im.tobytes()
    assert n==450


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path)
    p.add_argument('--stills',action='store_true')
    a=p.parse_args()
    if a.stills:
        list(compose(a.root,True))
    else:
        cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-hide_banner','-loglevel','error','-y',
             '-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','30','-i','-',
             '-an','-c:v','libx264','-threads','6','-preset','fast','-crf','15',
             '-pix_fmt','yuv420p','-movflags','+faststart',str(DEST/'archive/portfolio_demo.mp4')]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for frame in compose(a.root,False):
                proc.stdin.write(frame)
            proc.stdin.close()
            assert proc.wait()==0
        print('PASS 450 frames')

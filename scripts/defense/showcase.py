"""Encode the 60 s offline research reel. Args: E5 frames, E6 frames, optional --stills."""
import csv
import json
from pathlib import Path
from statistics import mean
import subprocess
import sys
from functools import lru_cache

from PIL import Image, ImageDraw
import imageio_ffmpeg
import film as first
from film import label as txt, BG, BLUE, GREEN, WHITE, MUTE, LINE, ORANGE, W, H

DIR = Path(sys.argv[2])
OUT = first.OUT/"extension"
TRACK = json.loads((DIR/"tracks.json").read_text())


def rows(name,**kw):
    with (OUT/(name+".csv")).open(encoding="utf8") as fp:
        return [r for r in csv.DictReader(fp) if all(r[k]==v for k,v in kw.items())]


def avg(group,k):
    return mean(float(r[k]) for r in group)


DEMO=dict(rig="Soldier",proportion="chibi")
LEGS=[rows("legs",**DEMO,foot="Left",release=k) for k in ("0","fit")]
SCORES=[rows("release",release=k) for k in ("0","fit")]
PH=rows("phases",**DEMO,motion="walk",band_mm="20",foot="Left")
ARMS=rows("arms")
WIDE=rows("arms_wide")
BONES=[rows("arms_pose",**DEMO,motion="walk",phase=k) for k in ("before","after")]
RAD=float(next(r["radius_mm"] for r in ARMS if r["rig"]=="Soldier" and
               r["proportion"]=="chibi" and r["motion"]=="walk"))/1000
COLORS=[BLUE,GREEN]


def base(chapter,title,detail):
    im=Image.new("RGB",(W,H),BG)
    d=ImageDraw.Draw(im)
    txt(d,68,55,chapter,26,GREEN,True)
    txt(d,1850,55,"CS440    /    MOTION RETARGETING",26,MUTE,True,"rm")
    d.line((68,93,1850,93),fill=LINE,width=2)
    txt(d,64,166,title,58,WHITE,True)
    txt(d,68,248,detail,32,MUTE)
    return im,d


@lru_cache(25)
def rendered(i):
    with Image.open(DIR/f"full_{i+1:02d}.png") as im:
        return im.convert("RGB").resize((W,H),Image.Resampling.LANCZOS)


def comparison(i,overlay=True):
    im=rendered(i).copy()
    d=ImageDraw.Draw(im)
    txt(d,64,53,"E6    /    SOLDIER    /    SHORT-LEG WALK",26,MUTE,True)
    txt(d,1856,53,f"FRAME   {i+1:02d}   /   25",26,WHITE,True,"rm")
    d.line((64,88,1856,88),fill=LINE,width=2)
    for j,label in enumerate(("Hard release","Temporal fit")):
        x=480+j*960
        txt(d,x,149,label,48,COLORS[j],True,"mm")
        if overlay:
            points=[(round(a*W),round(b*H)) for a,b in TRACK[i][j][0]]
            d.line(points,fill=BG,width=10)
            d.line(points,fill=WHITE,width=4)
            for k,(px,py) in enumerate(points):
                rad=14 if k==1 else 7
                d.ellipse((px-rad,py-rad,px+rad,py+rad),fill=COLORS[j],outline=BG,width=3)
    d.rectangle((0,914,W,H),fill=BG)
    for j,r in enumerate(LEGS):
        x=480+j*960
        txt(d,x,958,f"Left knee    {float(r[i]['flex']):.1f}°",42,COLORS[j],True,"mm")
    state="detector on" if LEGS[0][i]["support"]=="1" else "detector off"
    txt(d,960,1030,f"Left foot    /    {state}                 Both methods preserve the rolling target increments during support.",28,MUTE,False,"mm")
    return im


def knees(i,overlay=True):
    # Show the measured joint, avoiding an unrelated torso collision above it.
    source=comparison(i,overlay)
    im=source.copy()
    draw=ImageDraw.Draw(im)
    draw.rectangle((0,190,W,913),fill=BG)
    for j in range(2):
        x=round(TRACK[5][j][0][1][0]*W)
        im.paste(source.crop((x-337,518,x+337,914)).resize((946,556),Image.Resampling.LANCZOS),(7+960*j,254))
    return im


def detail(i):
    im,d=base("E6    /    SLOW MOTION","Follow the left knee as the foot unlocks",
              "The hard lock ends at frame 5. The fit spreads the correction into the swing.")
    pose=comparison(i)
    for j,r in enumerate(LEGS):
        xc=round(TRACK[5][j][0][1][0]*W)
        left=68+j*912
        im.paste(pose.crop((xc-361,518,xc+361,914)).resize((870,478),Image.Resampling.LANCZOS),(left,314))
        d.rectangle((left,314,left+870,378),fill="#122739")
        txt(d,left+24,346,["Hard release","Temporal fit"][j],33,COLORS[j],True)
        txt(d,left+836,346,f"{float(r[i]['flex']):.1f}°",33,WHITE,True,"rm")
        pts=[(left+100+162*k,1005-2.5*float(r[k+3]["flex"])) for k in range(5)]
        d.line(pts,fill=COLORS[j],width=6)
        for k,(x,y) in enumerate(pts):
            rad=14 if k+3==i else 7
            d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=WHITE if k+3==i else COLORS[j])
            txt(d,x,1025,str(k+4),26,WHITE if k+3==i else MUTE,True,"mm")
    txt(d,1850,165,f"FRAME {i+1:02d}",29,GREEN,True,"rm")
    return im


def result():
    im,d=base("E6    /    SIX WALKING CASES","Lower knee RMS came with a larger pose error",
              "We kept the same 80 support pairs. Each of the six cases has equal weight.")
    for col,(title,color) in enumerate(zip(["Hard release","Temporal fit"],COLORS)):
        txt(d,1170+430*col,365,title,38,color,True,"mm")
    for idx,(name,k,fmt) in enumerate([
            ("Knee flexion change   /   ° per frame²","knee_rms",".2f"),
            ("Sole drift   /   mm per pair","sole_mm",".3f"),
            ("End-effector error   /   % of height","ee_fraction",".3%")]):
        y=480+135*idx
        d.line((68,y-65,1850,y-65),fill=LINE,width=2)
        txt(d,68,y,name,36,WHITE,True)
        for j,h in enumerate(SCORES):
            txt(d,1170+430*j,y,format(avg(h,k),fmt),55,COLORS[j],True,"mm")
    txt(d,68,918,"Knee change is the RMS second difference of both knee angles at 24 fps.",32,MUTE)
    txt(d,68,992,"Drift and knee RMS rose slightly for standard Soldier. Only short-leg Soldier had a lower knee peak.",31,WHITE)
    return im


def windows(i):
    im,d=base("E7    /    SUPPORT DETECTION","Which frames count as contact?",
              "Short-leg Soldier, left foot. Each column is a frame. The last row uses the standard character’s timing.")
    for j,(name,key) in enumerate([("Ankle detector","ankle"),("Foot regions","phase"),("Source regions","source_phase")]):
        y=355+92*j
        txt(d,68,y,name,30,WHITE,True)
        for k,r in enumerate(PH):
            x=406+57*k
            c={"1":BLUE,"0":LINE,"both":GREEN,"heel":ORANGE,"front":"#cab4ff","free":LINE}[r[key]]
            d.rounded_rectangle((x,y-28,x+49,y+28),radius=5,fill=c)
    x=406+57*i
    d.rectangle((x-4,310,x+53,583),outline=WHITE,width=3)
    for j,(c,s) in enumerate([(BLUE,"Ankle"),(ORANGE,"Heel"),("#cab4ff","Forefoot"),(GREEN,"Both"),(LINE,"No contact detected")]):
        x=407+j*254
        d.rectangle((x,622,x+27,649),fill=c)
        txt(d,x+42,635,s,26,MUTE)
    for k,(name,file,field,methods) in enumerate([
            ("Target ankle windows","surface","sole_mm_per_pair",["ankle","roll"]),
            ("Source regions at 20 mm","rescore","sole_mm",["ankle","roll"])]):
        group=first.rows if not k else rows(file,band_mm="20")
        v=[avg([r for r in group if r["method"]==m],field) for m in methods]
        y=764+k*92
        txt(d,68,y,name,35,WHITE,True)
        txt(d,1030,y,f"{v[0]:.2f}   to   {v[1]:.2f} mm",39,BLUE,True,"mm")
        txt(d,1810,y,f"{100*(1-v[1]/v[0]):.1f}% lower",39,GREEN,True,"rm")
    txt(d,68,991,"Fixed ankle to rolling anchor, six walking cases. Neither window has independent contact labels.",31,MUTE)
    return im


def arms(i):
    im,d=base("E8    /    UPPER BODY","How far should we move the hand?",
              "Short-leg Soldier, front projection. The shaded region approximates the torso with a capsule.")
    for j,k in enumerate(BONES):
        pose=k[i]
        cx=453+935*j
        def point(b):
            return (cx-round((float(pose[b+"_x"])-float(pose["Spine_x"]))*610),
                    588-round((float(pose[b+"_z"])-float(pose["Spine_z"]))*610))
        radius=round(RAD*610)
        spine=[point(b) for b in ["Hips","Spine","Spine1","Spine2","Neck"]]
        for x,y in spine:
            d.ellipse((x-radius,y-radius,x+radius,y+radius),fill="#1a3449")
        d.line(spine,fill="#1a3449",width=2*radius)
        d.line(spine,fill="#668599",width=5)
        for side in ("Left","Right"):
            pts=[point(side+b) for b in ("Arm","ForeArm","Hand")]
            d.line([spine[-2]]+pts,fill=COLORS[j],width=10)
            for n,(x,y) in enumerate(pts):
                rad=17 if n==2 else 12
                d.ellipse((x-rad,y-rad,x+rad,y+rad),fill=COLORS[j],outline=WHITE,width=3)
        txt(d,cx,848,["Original pose","40 mm hand limit"][j],36,COLORS[j],True,"mm")
    txt(d,960,935,f"Mean skin depth inside the capsule    {avg(ARMS,'skin_before_mm'):.2f} to {avg(ARMS,'skin_after_mm'):.2f} mm    /    12 cases",36,WHITE,True,"mm")
    txt(d,960,1010,"The guarded search cut the largest hand shift from 141 to 40 mm. Intersections may remain.",30,MUTE,False,"mm")
    return im


def encode():
    sources=[(knees(5),"release"),(detail(5),"knee"),(result(),"summary"),
             (windows(4),"windows"),(arms(5),"arms")]
    for im,stem in sources:
        im.save(DIR/(stem+"_check.png"))
    sources[1][0].save(OUT/"knee.jpg",quality=96,subsampling=0)
    sources[3][0].save(OUT/"windows.png")
    if "--stills" in sys.argv:
        return
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-y","-f","rawvideo",
         "-pix_fmt","rgb24","-s","1920x1080","-r","24","-i","-","-an","-c:v","libx264",
         "-threads","8","-preset","fast","-crf","16","-pix_fmt","yuv420p","-movflags","+faststart",
         str(OUT/"showcase.mp4")]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        count=0
        def send(im,n):
            nonlocal count
            frame=im.tobytes()
            for _ in range(n):
                proc.stdin.write(frame)
            count+=n
        for i in range(24): send(first.overview(i,"1x"),1)
        for i in range(24): send(first.overview(i,"0.25x"),4)
        for i in range(6,10): send(first.close(i),36)
        send(first.findings(),168)
        for i in range(25): send(knees(i,False),1)
        for i in range(25): send(knees(i),4)
        send(knees(24),19)
        for i in range(3,8): send(detail(i),48)
        send(result(),168)
        for i in range(25): send(windows(i),9)
        send(windows(24),15)
        for _ in range(2):
            for i in range(25): send(arms(i),4)
        send(arms(24),16)
        proc.stdin.close()
        assert proc.wait()==0 and count==1440
    print("PASS 60 seconds at 24 fps")


if __name__=="__main__":
    encode()

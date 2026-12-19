"""Check guarded wrist displacement from the recorded world coordinates."""
import csv
import math
from pathlib import Path
from statistics import mean

out=Path(__file__).resolve().parents[1]/"results/defense/extension"


def read(name):
    with (out/name).open(encoding="utf8") as fp:
        return list(csv.DictReader(fp))


def key(r):
    return tuple(r[k] for k in ("rig","motion","proportion","frame"))


def check():
    poses=read("arms_pose.csv")
    before,after=({key(r):r for r in poses if r["phase"]==p} for p in ("before","after"))
    rows=read("arm_frames.csv")
    assert len(poses)==498 and len(before)==len(after)==len(rows)==249
    for r in rows:
        a,b=before[key(r)],after[key(r)]
        delta=[]
        for side in ("Left","Right"):
            coords=[side+"Hand_"+s for s in "xyz"]
            delta.append(1000*math.dist([float(a[k]) for k in coords],[float(b[k]) for k in coords]))
            assert 0<=int(r[side.lower()+"_deg"])<=12
        assert abs(float(r["hand_shift_mm"])-mean(delta)) < .003
        assert abs(float(r["peak_hand_mm"])-max(delta)) < .003 and max(delta)<=40.003
        assert float(r["after_mm"])<=float(r["before_mm"])+.001
    for c in read("arms.csv"):
        block=[r for r in rows if key(r)[:3]==key(dict(c,frame=0))[:3]]
        assert len(block)==int(c["frames"])
        for k in ("skin_before_mm","skin_after_mm","before_mm","after_mm","hand_shift_mm"):
            assert abs(mean(float(t[k]) for t in block)-float(c[k]))<1e-6
    print("PASS 249 guarded frames, both wrists and 12 case means")


if __name__=="__main__":
    check()

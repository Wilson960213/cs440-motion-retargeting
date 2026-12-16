"""Audit both detectors and transferred-mask denominators without bpy."""
from pathlib import Path
import csv
import statistics as st

ROOT=Path(__file__).resolve().parents[1]/"results/defense/extension"


def load(name):
    with (ROOT/name).open(encoding="utf8") as fp:
        return list(csv.DictReader(fp))


def check():
    counts, rows, scored = map(load, ["phase_counts.csv","phases.csv","rescore.csv"])
    assert len(rows)==1494 and len(counts)==36 and len(scored)==54
    def key(r):
        return tuple(r[k] for k in ["rig","motion","proportion","band_mm"])
    assert len({key(r) for r in counts})==36
    for group in counts:
        block=[r for r in rows if key(r)==key(group)]
        assert len(block)==2*int(group["frames"])
        def pairs(field):
            mask={(r["foot"],int(r["frame"])) for r in block if r[field] not in ("free","0")}
            return {(s,i) for s,i in mask if (s,i+1) in mask}
        for r in block:
            bits=sum(j for j,field in [(1,"heel_mm"),(2,"front_mm")] if float(r[field])<=int(r["band_mm"]))
            assert r["phase"]==["free","heel","front","both"][bits]
        a,b=pairs("ankle"),pairs("phase")
        assert [len(a),len(b),len(a&b)]==[int(group[k]) for k in ("ankle_pairs","region_pairs","shared")]
        assert sum(int(r["no_support"]) for r in block)==2*int(group["neither_frames"])
        if group["motion"]=="walk":
            subset=[r for r in scored if key(r)==key(group)]
            assert {r["method"] for r in subset}=={"ankle","roll","fit"}
            assert all(len(pairs("source_phase"))==int(r["pairs"]) and float(r["sole_mm"])>=0 for r in subset)
    for m in ("ankle","roll","fit"):
        x=[r for r in scored if r["method"]==m and r["band_mm"]=="20"]
        assert sum(int(r["pairs"]) for r in x)==165
        print(m,st.mean(float(r["sole_mm"]) for r in x))
    print("PASS E7 regions, stance windows and scoring denominators")


if __name__=="__main__":
    check()

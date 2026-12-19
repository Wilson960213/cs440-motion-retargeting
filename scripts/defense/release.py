"""E6. Compare hard release, three fade lengths, centering and temporal fitting."""
import argparse
import csv
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.defense import study as e5

OUT = ROOT / "results/defense/extension"
RIGS = ["Xbot", "Soldier"]
PROPS = ["standard", "chibi", "longleg"]


class Motion(e5.Capture):
    def __call__(self, ch, i, trace):
        super().__call__(ch, i, trace)
        for side in e5.SIDES:
            f = self.frames[-1][side]
            pts = np.array([ch.head_world(side+s) for s in ("UpLeg","Leg","Foot","ToeBase")], float)
            u, v = np.diff(pts[:3], axis=0)
            assert min(np.linalg.norm(u), np.linalg.norm(v)) > 0.01
            f["joints"] = pts
            f["angle"] = np.degrees(np.arctan2(np.linalg.norm(np.cross(u,v)), u@v))


def trial(rig, prop, level, offsets=None, release=0, record=False, clip="walk", observer=Motion):
    e5.clear_scene()
    cap = observer(record)
    params = dict(stance=e5.PARAMS["real"]["stance"], release_frames=release)
    if isinstance(release, str):
        params.update(release_frames=0, stance_fit={"weight": 0. if release=="center" else 2.,
                                                   "radius": 0 if release=="center" else 2})
    m = e5.run_cell(rig+".glb", clip, prop, e5.PROPS, level, params,
                    observer=cap, anchor_offsets=offsets)
    return cap, m


def export_mesh(cap, folder, name):
    folder.mkdir(exist_ok=True, parents=True)
    np.savez(folder/(name+".npz"), xyz=cap.xyz, faces=cap.faces,
             joints=[[f[s]["joints"] for s in e5.SIDES] for f in cap.frames])


def angles(cap):
    return np.array([[f[s]["angle"] for s in e5.SIDES] for f in cap.frames])


def rms(a):
    return float(np.sqrt(np.mean(a**2)))


def main(cache):
    rows, traces = [], []
    with (ROOT/"results/defense/surface.csv").open(encoding="utf8") as fp:
        baseline = {(r["rig"],r["proportion"]): float(r["sole_mm_per_pair"])
                    for r in csv.DictReader(fp) if r["motion"]=="walk" and r["method"]=="roll"}
    for rig in RIGS:
        for prop in PROPS:
            ref, _ = trial(rig, prop, "L0_naive")
            offsets = e5.corrections(ref)
            for length in (0, 1, 2, 3, "center", "fit"):
                keep = cache is not None and (rig,prop)==("Soldier","chibi")
                cap, m = trial(rig,prop,"L4_full", offsets, length, keep)
                assert all(a[s]["mask"]==b[s]["mask"] for a,b in zip(ref.frames,cap.frames,strict=True)
                           for s in e5.SIDES)
                if keep:
                    export_mesh(cap,cache,"release"+str(length))
                q = angles(cap)
                dd = np.diff(q, n=2, axis=0)
                measurements = e5.measure(ref,cap)
                sole = np.mean([r["drift_mm"] for r in measurements])
                if length==0:
                    assert abs(sole-baseline[rig,prop]) < 0.001
                key = dict(rig=rig, proportion=prop, release=length)
                swing = []
                for i,f in enumerate(cap.frames):
                    for j,s in enumerate(e5.SIDES):
                        height = float(f[s]["points"][:,2].min()*1000)
                        if not f[s]["mask"]:
                            swing.append(height)
                        joints = f[s]["joints"].flatten()
                        traces.append(dict(**key, frame=i+1, foot=s, support=int(f[s]["mask"]),
                                           flex=float(q[i,j]), clearance_mm=height,
                                           **{label+"_"+axis: round(float(val),6) for (label,axis),val
                                           in zip([(b,c) for b in ("hip","knee","ankle","toe")
                                                   for c in "xyz"],joints,strict=True)}))
                rows.append(dict(**key, pairs=len(measurements), sole_mm=sole, knee_rms=rms(dd),
                                 peak_deg=float(abs(dd).max()), correction_rms=rms(np.diff(q-angles(ref),n=2,axis=0)),
                                 swing_clearance_mm=np.mean(swing), ee_fraction=m["m4_trajectory_error"],
                                 ground_mm=1000*m["m3_grounding_m"]))
                print("E6",rig,prop,length,round(sole,4),round(rms(dd),3),flush=True)
    assert len(rows)==36 and len(traces)==1764
    e5.save(OUT/"release.csv",rows)
    e5.save(OUT/"legs.csv",traces)


if __name__=="__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--cache",type=Path)
    main(p.parse_args().cache)

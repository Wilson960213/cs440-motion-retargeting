"""E7. Geometry-only phase labels on the ungrounded skinned motion."""
from pathlib import Path
import sys
from copy import copy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.defense.release import RIGS, PROPS, Motion, OUT, trial, e5


class Regions(Motion):
    def __call__(self,ch,i,trace):
        super().__call__(ch,i,trace)
        if i == 0:
            self.ends = {}
            inv = ch.arm.matrix_world.inverted()
            for side in e5.SIDES:
                # Partition once in bind pose. Inclined feet must retain their labels.
                a,b = [np.array(ch.bone(side+s).bone.head_local, float)
                       for s in ("Foot","ToeBase")]
                axis = b-a
                assert np.linalg.norm(axis)>1e-8
                positions = []
                for j,idx in self.indices[side]:
                    obj = ch.meshes[j]
                    matrix = inv @ obj.matrix_world
                    positions.extend(np.array(matrix @ obj.data.vertices[int(k)].co) for k in idx)
                depth = (np.array(positions) - a) @ axis
                lo,hi = np.quantile(depth,[.35,.65])
                assert lo < hi
                self.ends[side] = (depth<=lo,depth>=hi)
        for side in e5.SIDES:
            f = self.frames[-1][side]
            f["ends"] = [float(f["points"][m,2].min()) for m in self.ends[side]]


def phases(z, floor, band):
    """Four local states. An unsupported frame is not proof of true flight."""
    hit = np.asarray(z) <= floor+band
    return np.array(["free","heel","front","both"])[hit[...,0].astype(int)+2*hit[...,1]]


def pairs(mask):
    return mask[1:] & mask[:-1]


def main():
    summary, timeline, rescored = [], [], []
    for rig in RIGS:
        for motion in ("walk","run"):
            source = {}
            for prop in PROPS:
                cap,_ = trial(rig,prop,"L0_naive",clip=motion,observer=Regions)
                z = np.array([[f[s]["ends"] for s in e5.SIDES] for f in cap.frames])
                floor = float(np.quantile(z.min(axis=(1,2)),.10))
                flags = np.array([[f[s]["mask"] for s in e5.SIDES] for f in cap.frames])
                if motion=="walk":
                    offset = e5.corrections(cap)
                    candidates = {
                        "ankle":trial(rig,prop,"L4_full")[0],
                        "roll":trial(rig,prop,"L4_full",offset)[0],
                        "fit":trial(rig,prop,"L4_full",offset,"fit")[0],
                    }
                for band in (10,20,30):
                    t = phases(z,floor,band*.001)
                    if prop=="standard":
                        source[band]=t.copy()
                    assert t.shape == source[band].shape
                    supported = t!="free"
                    gap = ~supported.any(1)
                    base, geom = pairs(flags), pairs(supported)
                    key = dict(rig=rig,motion=motion,proportion=prop,band_mm=band)
                    if motion=="walk":
                        # Source windows only affect scoring. All methods keep the E5 detector.
                        test = copy(cap)
                        test.frames = [{s:dict(f[s],mask=bool(source[band][i,j]!="free"))
                                        for j,s in enumerate(e5.SIDES)} for i,f in enumerate(cap.frames)]
                        for method,record in candidates.items():
                            values=e5.measure(test,record)
                            assert len(values)==pairs(source[band]!="free").sum()
                            rescored.append(dict(**key,method=method,pairs=len(values),
                                           sole_mm=np.mean([p['drift_mm'] for p in values])))
                    summary.append(dict(**key,frames=len(z),ankle_pairs=int(base.sum()),
                                        region_pairs=int(geom.sum()), shared=int((base&geom).sum()),
                                        neither_frames=int(gap.sum()),
                                        **{k:int((t==k).sum()) for k in ("heel","front","both","free")}))
                    for i in range(len(z)):
                        for j,side in enumerate(e5.SIDES):
                            timeline.append(dict(**key,frame=i+1,foot=side,ankle=int(flags[i,j]),
                                                 source_phase=source[band][i,j],phase=t[i,j],heel_mm=(z[i,j,0]-floor)*1000,
                                                 front_mm=(z[i,j,1]-floor)*1000,no_support=int(gap[i])))
                    # Only a controlled geometric perturbation, no measured flight labels.
                    raised=z.copy()
                    raised[4:8]+=.15
                    assert np.all(phases(raised,floor,band*.001)[4:8]=="free")
    assert len(summary)==36
    e5.save(OUT/"phase_counts.csv",summary)
    e5.save(OUT/"phases.csv",timeline)
    e5.save(OUT/"rescore.csv",rescored)
    for b in (10,20,30):
        print("RESCORE",b,[(m,sum(r["pairs"] for r in rescored if r["band_mm"]==b and r["method"]==m),
            np.mean([r["sole_mm"] for r in rescored if r["band_mm"]==b and r["method"]==m]).item())
            for m in candidates])
    for motion in ("walk","run"):
        for b in (10,20,30):
            group=[r for r in summary if r["motion"]==motion and r["band_mm"]==b]
            print("E7",motion,b,{k:sum(r[k] for r in group)
                  for k in ("ankle_pairs","region_pairs","shared","neither_frames","frames")})


if __name__=="__main__":
    main()

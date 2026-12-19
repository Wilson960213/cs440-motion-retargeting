"""Check the mathematical constraint, optimality and exported E6 measurements."""
import csv
from pathlib import Path
import sys
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.retarget.stance_fit import fit_residuals


def test_fit():
    rng = np.random.default_rng(440)
    for n in (0,1,2,3,23):
        for m in (np.zeros(n,bool),np.ones(n,bool),rng.random(n)>.5):
            r=rng.normal(size=(n,2))
            r[~m]=0.
            x=fit_residuals(m,r)
            assert x.shape == r.shape
            both=m[1:] & m[:-1]
            np.testing.assert_allclose(np.diff(x,axis=0)[both], np.diff(r,axis=0)[both],atol=1e-11)
            d=np.diff(np.eye(n),n=2,axis=0)
            assert (x*x).sum()+2*((d@x)**2).sum() <= (r*r).sum()+2*((d@r)**2).sum()+1e-10
            grad=x+2*d.T@d@x
            for i in range(n):
                if m[i]:
                    if i and m[i-1]:
                        continue
                    end=next((j for j in range(i+1,n) if not m[j]),n)
                    assert np.linalg.norm(grad[i:end].sum(0)) < 1e-9
                elif any(m[max(0,i-2):i+3]):
                    assert np.linalg.norm(grad[i])<1e-9
                else:
                    assert not x[i].any()


def test_release():
    path=ROOT/"results/defense/extension"
    def load(name):
        with (path/name).open(encoding="utf8") as f:
            return list(csv.DictReader(f))
    legs, cases = load("legs.csv"),load("release.csv")
    assert len(legs)==1764 and len(cases)==36
    def key(r):
        return r["rig"],r["proportion"],r["release"]
    assert len(set(map(key,cases)))==36
    masks={}
    for r in cases:
        sides=[]
        for s in ("Left","Right"):
            rows=[t for t in legs if key(t)==key(r) and t["foot"]==s]
            mask=[int(x["support"]) for x in rows]
            k=key(r)[:2]+(s,)
            assert masks.setdefault(k,mask)==mask
            assert [int(x["frame"]) for x in rows]==list(range(1,len(rows)+1))
            sides.append([float(x["flex"]) for x in rows])
        assert sum(sum(a*b for a,b in zip(m,m[1:])) for m in
                   [masks[key(r)[:2]+(s,)] for s in ("Left","Right")])==int(r["pairs"])
        rms=np.sqrt(np.mean(np.diff(sides,n=2,axis=1)**2))
        assert abs(float(r["knee_rms"])-rms)<1e-6
        assert float(r["ground_mm"])<.001
    for method in ("0","fit"):
        block=[r for r in cases if r["release"]==method]
        assert sum(int(r["pairs"]) for r in block)==80
        print(method, {k:np.mean([float(r[k]) for r in block]).item()
                       for k in ["sole_mm","knee_rms","ee_fraction"]})


if __name__=="__main__":
    test_fit()
    test_release()
    print("PASS E6 constraint, objective, gradient, frozen masks and bilateral knee traces")

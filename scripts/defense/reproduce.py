"""Replay the legacy protocol outside the tracked results and check all fields."""
import argparse
import csv, sys, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def compare(out):
    worst = 0.
    count = 0
    for i,n in enumerate([45,75,10,12],1):
        def read(base):
            with (base/f'real_e{i}.csv').open(encoding='utf8',newline='') as f:
                return list(csv.DictReader(f))
        ref,test = read(ROOT/'results/csv'),read(out)
        assert len(ref)==len(test)==n
        for a,b in zip(ref,test):
            count += 1
            assert a.keys()==b.keys()
            for key in a:
                if key=='seconds' or a[key]==b[key]:
                    continue
                error=abs(float(a[key])-float(b[key]))
                assert error<=1e-6,(i,key,a[key],b[key])
                worst=max(error,worst)
    print(f'PASS {count} rows; max absolute delta {worst:.3g} excluding seconds')

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="Separate folder for E1-E4, e.g. work/replay")
    parser.add_argument("--compare-only", action="store_true", help="Read an existing replay without Blender")
    args = parser.parse_args()
    if not __debug__:
        parser.error('Run without -O so numerical assertions are enabled.')
    out = args.out.resolve()
    if out == (ROOT/'results/csv').resolve():
        parser.error('Choose a separate directory from the reference CSV files.')
    if not args.compare_only:
        import experiments.run_real_experiments as e
        import bpy
        out.mkdir(parents=True,exist_ok=True)
        e.RESULTS=str(out)
        for run in (e.run_e1,e.run_e2,e.run_e3,e.run_e4):
            run()
            assert bpy.context.scene.render.fps==24
        print('bpy', bpy.app.version_string, 'legacy scene fps',bpy.context.scene.render.fps)
    compare(out)

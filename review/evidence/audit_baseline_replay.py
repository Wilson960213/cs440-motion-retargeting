"""Run all original baseline configurations and compare in memory, ignoring wall time."""
import os,sys,csv,math,argparse
from pathlib import Path
os.environ["CUDA_VISIBLE_DEVICES"]="-1"
sys.path.insert(0,str(Path.cwd()))
from experiments import run_real_experiments as experiment

def compare(out):
    summary=[]
    def check(name,actual):
        with (Path("results/csv")/name).open(encoding='utf8') as f:
            expected=list(csv.DictReader(f))
        maximum=0
        key=''
        missing=0
        assert len(expected)==len(actual)
        for i,(a,b) in enumerate(zip(expected,actual,strict=True),1):
            assert set(a)==set(b)
            for k,x in a.items():
                if k=='seconds':continue
                if k in ('motion','proportion','level'):
                    assert x==b[k]
                    continue
                left,right=float(x),float(b[k])
                if math.isnan(left) or math.isnan(right):
                    assert math.isnan(left) and math.isnan(right) and k=='m2_foot_sliding'
                    missing+=1
                    continue
                assert math.isfinite(left) and math.isfinite(right)
                d=abs(left-right)
                if d>maximum:
                    maximum=d
                    key=f'{i}/{k}'
        print('CHECK',name,len(actual),missing,maximum,key,flush=True)
        summary.append(dict(table=name,rows=len(actual),m2_undefined=missing,max_abs_diff=maximum,row_field=key))
    # Keep the driver's experiment definitions and replace only the file sink.
    experiment.write_csv=check
    for experiment_fn in (experiment.run_e1,experiment.run_e2,experiment.run_e3,experiment.run_e4):
        experiment_fn()
    out.mkdir(exist_ok=True,parents=True)
    with (out/'replay_deltas.csv').open('w',newline='',encoding='utf8') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(summary)
    assert sum(r['rows'] for r in summary)==142 and max(r['max_abs_diff'] for r in summary)<1e-6
    print('PASS baseline replay with CUDA_VISIBLE_DEVICES=-1')

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,default=Path(__file__).parent)
    compare(parser.parse_args().out)

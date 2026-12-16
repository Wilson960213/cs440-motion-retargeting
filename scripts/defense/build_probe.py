"""Build a self-contained, offline E5 diagnostic from the four probe tables."""
from pathlib import Path
import json,csv,sys,statistics
root=Path(__file__).resolve().parent
folder=Path(sys.argv[1])
def load(name):
    with (folder/f'probe_{name}.csv').open(encoding='utf-8') as f:
        return list(csv.DictReader(f))
cases=load('cases')
pairs=load('pairs')
legs=load('leg')
knees=load('knees')
methods=['ankle','r25','r50','r75','roll']
data=[]
for m in methods:
    isDemo=lambda r: r['method']==m and r['rig']=='Soldier' and r['proportion']=='chibi'
    q=[r for r in knees if isDemo(r) and r['foot']=='Left']
    j=[r for r in legs if isDemo(r)]
    pair,=[r for r in pairs if isDemo(r) and r['frame_from']=='4' and r['foot']=='Left']
    points=[[[float(r[b+'_y']),float(r[b+'_z'])] for b in ('hip','knee','ankle','toe')] for r in j]
    data.append(dict(leg=points,angle=[float(r['flex_deg']) for r in q],
       support=[int(r['support']) for r in q],raw=[float(r['raw_deg']) for r in q],
       sample=float(pair['drift_12mm']),groups=[
       [float(r['drift_'+str(b)+'mm']) for b in (6,12,24)]+[float(r['near10_drift_mm']),float(r['knee_total_rms_deg_per_frame2']),int(r['pairs']),int(r['near10'])]
       for r in cases if r['method']==m]))
assert len(pairs)==400 and len(cases)==30 and all(len(d['groups'])==6 and len(d['leg'])==25 for d in data)
assert round(data[4]['sample'],2)==3.25
for b in range(4):
    init,final=[statistics.mean(r[b] for r in data[i]['groups']) for i in (0,4)]
    print(b,init,final,round((1-final/init)*100,1))
for i,d in enumerate(data):
    print(i,d['sample'],d['angle'][3:6])
(folder/'CS440_Contact_Lab.html').write_text((root/'contact_template.html').read_text(encoding='utf-8').replace('@@DATA@@',json.dumps(data,separators=(',',':'))),encoding='utf-8')

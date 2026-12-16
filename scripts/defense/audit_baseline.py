"""Read-only CS440 baseline audit. Run from the checkout root with Python + numpy."""
import base64
import ast
import csv
import hashlib
import json
from pathlib import Path
import re
import struct
import zipfile
import numpy as np


def read(name):
    return json.loads(Path(name).read_text(encoding='utf8'))


def audit_tables():
    tables = []
    for ix, expected in enumerate((45, 75, 10, 12), 1):
        path = Path(f'results/csv/real_e{ix}.csv')
        with path.open(encoding='utf8', newline='') as f:
            rows = list(csv.DictReader(f))
        assert len(rows) == expected
        tables.append(rows)
        print(path.name, len(rows), 'missing m2', sum(np.isnan(float(r['m2_foot_sliding'])) for r in rows),
              'sha256', hashlib.sha256(path.read_bytes()).hexdigest())
    e1, e2, e3, e4 = tables
    key = lambda r: (r['motion'], r['proportion'], r['level'])
    bykey = {key(r): r for r in e2}
    assert len(bykey) == len(e2) and len(set(map(key, e1))) == len(e1)
    ms = ['m2_foot_sliding','m3_grounding_m','m4_fidelity','m1_penetration']
    for r in e1:
        for m in ms:
            assert np.isclose(float(r[m]), float(bykey[key(r)][m]), equal_nan=True, atol=1e-6)
    print('E1/E2 shared cells agree. Stage, N(m2), means:', *ms)
    for level in dict.fromkeys(r['level'] for r in e2):
        rr = [r for r in e2 if r['level']==level]
        values = np.array([[float(r[m]) for m in ms] for r in rr])
        print(level, np.isfinite(values[:,0]).sum(), np.nanmean(values,axis=0).round(7))
    print('L0 rows with inferred travel > 0:', sum(r['level']=='L0_naive' and float(r['travel_m'])>0 for r in e2))
    print('E2 no pairs:', sorted({key(r)[:2] for r in e2 if np.isnan(float(r[ms[0]]))}))
    print('E3 motion, valid rows:', [(a,sum(int(np.isfinite(float(r[ms[0]]))) for r in e3 if r['motion']==a)) for a in ('walk','run')])
    print('E4 clips:',set(r['motion'] for r in e4))
    with Path('assets/rigs/real/Xbot.glb').open('rb') as f:
        f.seek(12)
        size, kind = struct.unpack('<II',f.read(8))
        assert kind == 0x4E4F534A
        gltf = json.loads(f.read(size))
    for a in gltf['animations']:
        frames = {int(r['frames']) for r in e2 if r['motion']==a['name']}
        if frames:
            seconds = max(gltf['accessors'][s['input']]['max'][0] for s in a['samplers'])
            print(a['name'], 'GLB end (s)', round(seconds,5), 'CSV frames', sorted(frames))


def audit_web():
    data = Path('assets/web/data')
    catalog = read(data/'catalog.json')
    clips = {x['clip'] for x in catalog['clips']}
    for avatar in catalog['avatars']:
        name = avatar['id']
        assert Path('assets/rigs/anime',name+'.vrm').exists()
        obj = read(data/f'anim_{name}.json')
        assert clips == set(obj['clips']) and len(obj['bones']) == 22
        normerr, transitions = [], []
        for key, clip in obj['clips'].items():
            n = clip['frames']
            assert clip['fps'] == catalog['fps'] and n>1
            def unpack(k,shape):
                arr = np.frombuffer(base64.b64decode(clip[k],validate=True),dtype='<f4').reshape(shape)
                assert np.isfinite(arr).all()
                return arr
            q = unpack('rot',(n,len(obj['bones']),4)).astype(float)
            unpack('hips',(n,3))
            norms = np.linalg.norm(q,axis=2)
            normerr.append(np.max(np.abs(norms-1)))
            q /= norms[...,None]
            dot = np.sum(q[0]*q[-1],axis=1)
            deg = np.degrees(2*np.arccos(np.clip(np.abs(dot),0,1)))
            transitions.append((round(float(deg.max()),1), key, obj['bones'][deg.argmax()]))
        print(name,len(clips),'max |norm-1|',max(normerr),'largest loop gap (deg)',max(transitions))
    cuts = read('results/blender_anime/showcase/meta.json')
    print('showcase',len(cuts),sum(c['frames'] for c in cuts),'absolute paths',sum(Path(c['dir']).is_absolute() for c in cuts))


def audit_deck():
    with zipfile.ZipFile('docs/cs440_final_slides.pptx') as z:
        for kind in ('slide','notesSlide'):
            print(kind,len([p for p in z.namelist() if re.fullmatch(f'ppt/{kind}s/{kind}[0-9]+.xml',p)]))
    durations = re.findall(r'^\| \d+ \|[^|]+\| (\d+):(\d+) ',Path('docs/cs440_qa_prep.md').read_text(encoding='utf8'),re.M)
    print('talk durations',len(durations),'total seconds',sum(int(m)*60+int(s) for m,s in durations))


def audit_interfaces():
    tree = ast.parse(Path('src/io/bpy_loader.py').read_text(encoding='utf8'))
    name = 'apply_pose_to_armature'
    fn = next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name == name)
    for node in ast.walk(tree):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id == name:
            print(name,'required',len(fn.args.args)-len(fn.args.defaults),'supplied',len(node.args)+len(node.keywords),'at',node.lineno)
    for rig in ('xbot','soldier'):
        obj = read('results/blender_real/'+rig+'/metrics.json')
        lo,hi = obj['naive']['body_z_range_m']
        print(rig,'demo height field',obj['target']['height_m'],'extent',round(hi-lo,4),'frames',obj['source']['frames'])


if __name__=='__main__':
    audit_tables()
    audit_web()
    audit_deck()
    audit_interfaces()

"""Read the released slides and notes. Check data and timing without PowerPoint."""
import csv
import math
import re
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
DOC = ROOT / 'docs'
STUDY = ROOT / 'results/defense'
AUDIT = ROOT / 'review/evidence'


def load(path, **criteria):
    with path.open(encoding='utf8') as f:
        return [r for r in csv.DictReader(f) if all(r[k] == v for k, v in criteria.items())]


def words(el):
    return ' '.join(e.text or '' for e in el.iter() if e.tag.endswith('}t'))


def check():
    slides, notes, tables = {}, {}, {}
    picture_count = {1: 1, 2: 2, 3: 2, 4: 2, 8: 2, 9: 2, 11: 1}
    with ZipFile(DOC / 'CS440_Defense.pptx') as z:
        assert z.testzip() is None
        for part, out in (('slide', slides), ('notesSlide', notes)):
            stem = f'ppt/{part}s/{part}'
            assert sum(bool(re.fullmatch(stem+r'\d+\.xml', n)) for n in z.namelist()) == 12
            for i in range(1, 13):
                xml = ET.fromstring(z.read(f'{stem}{i}.xml'))
                out[i] = words(xml)
                assert '\ufffd' not in out[i] and not re.search(r'\w\?\w', out[i]), (part, i)
                if part == 'notesSlide':
                    paras = xml.findall('.//{*}p')
                    labels = [words(p).strip() for p in paras]
                    a, b = labels.index('Notes'), labels.index('Sources')
                    assert 0 <= a < b and labels[b - 2:b] == ['', ''], i
                    for k in (a, b):
                        assert paras[k].find('.//{*}rPr').get('b') in ('1', 'true')
                    for k, label in enumerate(labels):
                        if label and k not in (a, b):
                            assert paras[k].find('.//{*}buChar') is not None, (i, label)
                if part == 'slide':
                    pics = xml.findall('.//{*}pic')
                    assert len(pics) == picture_count.get(i, 0), i
                    if len(pics) == 2:
                        boxes = []
                        for pic in pics:
                            tr = pic.find('.//{*}xfrm')
                            off, ext = tr.find('{*}off'), tr.find('{*}ext')
                            boxes.append(tuple(map(int, [off.get('x'), off.get('y'), ext.get('cx'), ext.get('cy')])))
                        a, b = sorted(boxes)
                        assert a[1:] == b[1:] and a[0] + a[2] < b[0], (i, boxes)
                        assert len({tuple(p.find('.//{*}blip').attrib.items()) for p in pics}) == 2, i
                    rows = [[words(c) for c in r.findall('{*}tc')] for r in xml.findall('.//{*}tbl/{*}tr')]
                    if rows:
                        tables[i] = rows[1:]
    assert sorted(tables) == [5, 6, 7, 10, 12]
    guide = (DOC/'defense_guide.md').read_text(encoding='utf8')
    cues = re.findall(r'^\| (\d+) \| (\d+):(\d+) \| (.*) \|$', guide, re.M)
    assert len(cues) == 12
    def clock(t):
        return f'{t//60}:{t%60:02d}'
    start = 0
    for i, (index, m, sec, line) in enumerate(cues, 1):
        end = start + 60*int(m) + int(sec)
        role = 'Wang' if i < 6 else 'Luo'
        assert int(index) == i and f'{clock(start)}–{clock(end)}' in notes[i], i
        assert role in notes[i] and 'Sources' in notes[i] and len(notes[i]) > 90
        if i == 5:
            assert end == 215
        if i == 10:
            assert (start, end) == (385, 475) and 'contact.mp4' in notes[i]
        start = end
    assert start == 550
    def require(i, *values):
        for v in values:
            assert v in slides[i] and v in cues[i-1][3], (i, v)

    for i, row in enumerate(tables[5], 1):
        cells = load(ROOT/f'results/csv/real_e{i}.csv')
        assert row[1:] == [str(len(cells)), str(sum(math.isfinite(float(c['m2_foot_sliding'])) for c in cells))]
    require(5, '142', '94')
    for prop, row in zip(('standard', 'chibi', 'longleg'), tables[6], strict=True):
        values = []
        for level in ('L0_naive', 'L4_full'):
            group = load(AUDIT/'e1_coverage.csv', level=level, proportion=prop)
            valid = [float(r['m2_H']) for r in group if int(r['pairs'])]
            assert int(row[1]) == len(valid)
            assert row[2] == next(r['pairs'] for r in group if r['motion'] == 'walk')
            values.append(f'{mean(valid):.4f}')
        assert row[3:] == values
    walk = load(STUDY/'checks/e1_fixed.csv', motion='walk', level='L4_full', window='standard')
    require(6, '0.210 H', '0.786 H', *(f"{float(r['ankle_mm']):.2f}" for r in walk))
    for method in ('ankle', 'roll'):
        r, = load(STUDY/'pairs.csv', motion='walk', rig='Xbot', proportion='chibi',
                  frame_index='7', foot='Left', method=method)
        require(4, f"{float(r['drift_mm']):.2f}", f"{float(r['ankle_mm']):.2f}")
    hit = load(AUDIT/'surface_check.csv', weight_gt='0.5')
    assert len(hit) == 249
    require(7, '249', *(str(sum(int(r[k]) > 0 for r in hit)) for k in ('pairs_before', 'pairs_after')))
    soldier = [r for r in hit if (r['rig'], r['motion'], r['proportion']) == ('Soldier','walk','chibi')]
    assert len(soldier) == 25 and all(int(r['pairs_after']) for r in soldier)
    assert 'transfer.mp4' in notes[2] and '7 seconds' in notes[2]
    assert all('three styles' not in t and 'three versions' not in t for t in slides.values())
    assert 'transfer.mp4' in guide and 'portfolio_demo.mp4' not in guide
    avatar_rows = load(STUDY/'checks/avatars.csv')
    assert len(avatar_rows) == len({(r['avatar'],r['motion']) for r in avatar_rows}) == 45
    assert len({r['avatar'] for r in avatar_rows}) == 3 and len({r['motion'] for r in avatar_rows}) == 15
    assert {r['bones'] for r in avatar_rows} == {'22'}
    assert sum(int(r['frames']) for r in avatar_rows) == 3807
    for method, band, key, count in [('surface.csv', {}, 'sole_mm_per_pair', 80),
                                     ('extension/rescore.csv', {'band_mm':'20'}, 'sole_mm', 165)]:
        scores = []
        for mode in ('ankle', 'roll'):
            rows = load(STUDY/method, motion='walk', method=mode, **band)
            assert len(rows) == 6 and sum(int(r['pairs']) for r in rows) == count
            scores.append(mean(float(r[key]) for r in rows))
        require(10, str(count), *(f'{x:.2f}' for x in scores), f'{(1-scores[1]/scores[0]):.1%}')
    expected = []
    for rig in ('Xbot', 'Soldier'):
        for prop, label in [('standard', 'standard'), ('chibi', 'short'), ('longleg', 'long')]:
            data = load(STUDY/'surface.csv', rig=rig, motion='walk', proportion=prop)
            a, b = [next(row for row in data if row['method'] == mode) for mode in ('ankle','roll')]
            assert a['pairs'] == b['pairs']
            expected.append([rig+' '+label, a['pairs'], *(f"{float(row['sole_mm_per_pair']):.2f}" for row in (a,b))])
    assert tables[10] == expected
    require(2,'22','3,807')
    require(3,'0.438','0.470')
    for row,budget in zip(tables[7][2:], ['40','125'],strict=True):
        data=load(STUDY/'checks/mesh_guard.csv',budget_mm=budget)
        peak=max(float(r[side+'_mm']) for r in data for side in ['left','right'])
        assert row[1:]==[budget+' mm',f"{sum(int(r['post50'])>0 for r in data)} / 249",f"{peak:.2f} mm"]
    for budget, expected in [('40',25), ('125',0)]:
        case = load(STUDY/'checks/mesh_guard.csv',rig='Soldier', motion='walk',
                    proportion='chibi',budget_mm=budget)
        assert len(case) == 25 and sum(int(r['post50']) > 0 for r in case) == expected
    held=load(STUDY/'checks/holdout.csv',budget_mm='125')
    assert {r['motion'] for r in held if int(r['post50']) > 0} == {'Sprint'}
    require(7,f"{sum(int(r['post50'])>0 for r in held)} of {len(held)}")
    flight = load(STUDY/'checks/flight_transfer.csv', motion='run', method='envelope', target='standard')
    require(8, *(f"{float(r['retention_pct']):.1f}%" for r in flight))
    grid = load(AUDIT/'e4_frozen.csv')
    case, = load(STUDY/'checks/avatars.csv',avatar='AvatarSample_A',motion='Salsa_Dancing')
    require(9,case['frames'],f"{float(case['legacy_shoe_abs_mm']):.2f}")
    require(9,'30 of 121')
    assert 'frame 92' in slides[2] and 'frame 92' in slides[9]
    for avatar, selected, hit_count in [('A',92,30), ('B',50,38)]:
        rows = load(STUDY/f'checks/shoe_{avatar}.csv')
        assert [int(r['frame']) for r in rows] == list(range(30, 151))
        assert sum(int(r['triangle_pairs']) > 0 for r in rows) == hit_count
        assert int(rows[selected-30]['triangle_pairs']) == 0
        if avatar == 'A':
            assert int(rows[70-30]['shin_pairs']) == 67
            assert float(rows[92-30]['shoe_x_gap_mm']) > 140
            assert float(rows[92-30]['shin_x_gap_mm']) > 100
            assert abs(mean(abs(float(r['before_mm'])) for r in rows)-float(case['legacy_shoe_abs_mm'])) < .001
            assert max(abs(float(r['after_mm'])) for r in rows) < .1
    for prop, frame in [('chibi','16'),('standard','5')]:
        run, = load(STUDY/'checks/mesh_guard.csv', rig='Xbot', motion='run',
                    proportion=prop, frame=frame, budget_mm='40')
        assert int(run['pre50']) == 0
    default, = [r for r in grid if (r['v'], r['h']) == ('0.008','0.035')]
    for r in [grid[0],default,grid[-1]]:
        score=f"{float(r['default_ankle_mm_per_pair']):.3f}"
        assert score in notes[9] and score in guide
    assert grid[-1]['reach_max'] in notes[9] and grid[-1]['reach_max'] in guide
    for row, win in zip(tables[12], ('both', 'source_only'), strict=True):
        sub = load(AUDIT/'overlap.csv', band='20', window=win)
        cases = {(r['rig'], r['prop']) for r in sub}
        assert len(cases) == 6 and int(row[1]) == len(sub)
        for n, k in enumerate(('ankle', 'roll'), 2):
            v = mean(mean(float(r[k]) for r in sub if (r['rig'],r['prop']) == case) for case in cases)
            assert row[n] == f'{v:.2f}'
        require(12, *row[1:])
    print('PASS slides, notes, timing, native tables and measured examples')


if __name__ == '__main__':
    check()

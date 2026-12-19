"""Read the released slides and notes. Check data and timing without PowerPoint."""
import csv, json, io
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


def frame_count(raw):
    """Skip GIF sub-blocks so arbitrary compressed bytes cannot count as frames."""
    assert raw[:6] == b'GIF89a'
    def palette(flags):
        return 3 * (2 << (flags & 7)) if flags & 128 else 0
    index, count = 13 + palette(raw[10]), 0
    while raw[index] != 0x3b:
        if raw[index] == 0x2c:
            index += 11 + palette(raw[index + 9])
            count += 1
        else:
            assert raw[index] == 0x21
            index += 2
        while raw[index]:
            index += 1 + raw[index]
        index += 1
    return count


def check():
    slides, notes, tables = {}, {}, {}
    pages = {1:19, 2:30, 3:17, 4:8, 6:8, 9:17, 10:25, 11:14}
    talk = json.loads((DOC/'talk.json').read_text(encoding='utf8'))
    assert len(talk)==12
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
                    assert len(pics) == int(i in pages), i
                    if pics:
                        rels = ET.fromstring(z.read(f'ppt/slides/_rels/slide{i}.xml.rels'))
                        rid = next(iter(pics[0].find('.//{*}blip').attrib.values()))
                        target, = [e.get('Target') for e in rels if e.get('Id')==rid]
                        raw=z.read('ppt/media/'+target.split('/')[-1])
                        assert frame_count(raw)==pages[i],i
                    rows = [[words(c) for c in r.findall('{*}tc')] for r in xml.findall('.//{*}tbl/{*}tr')]
                    if rows:
                        tables[i] = rows[1:]
    assert sorted(tables) == [5, 7, 8, 10, 12]
    with ZipFile(DOC/'CS440_Defense.pptx') as z:
        chart=ET.fromstring(z.read('ppt/slides/charts/chart1.xml'))
        gains=[float(e.text) for e in chart.findall('.//{*}val/{*}numRef/{*}numCache/{*}pt/{*}v')]
        with ZipFile(io.BytesIO(z.read('ppt/slides/charts/embeddings/package.xlsx'))) as wb:
            sheet=ET.fromstring(wb.read('xl/worksheets/sheet1.xml'))
            assert 'Source' in words(sheet)
            nums=[float(cell.find('{*}v').text) for cell in sheet.findall('.//{*}c') if cell.get('t')=='n']
            assert len(nums)==len(gains)==4 and all(math.isclose(a,b) for a,b in zip(nums,gains))
    for row,b,gain in zip(tables[8],[0,10,20,30],gains,strict=True):
        path=STUDY/('extension/rescore.csv' if b else 'surface.csv')
        where={'band_mm':str(b)} if b else {}
        groups=[load(path,motion='walk',method=m,**where) for m in ('ankle','roll')]
        key='sole_mm' if b else 'sole_mm_per_pair'
        a,c=[mean(float(v[key]) for v in group) for group in groups]
        assert row[1:]==[str(sum(int(v['pairs']) for v in groups[0])),f'{a:.2f}',f'{c:.2f}']
        assert math.isclose(round(1-c/a,3),gain)
    srt=(STUDY/'rehearsal.srt').read_text(encoding='utf8')
    assert [s.splitlines()[2] for s in srt.strip().split('\n\n')]==[v for t in talk for _,v in t[3]]
    field=(STUDY/'CS440_Field.html').read_text(encoding='utf8')
    guide = (DOC/'defense_guide.md').read_text(encoding='utf8')
    roles = re.findall(r'\*\*(Wang Ruifan|Luo Weicheng)\s+(\d+:\d+–\d+:\d+)\*\*', guide)
    current = json.loads((DOC/'presenter.json').read_text(encoding='utf8'))
    assert len(current) == 12 and roles == [(row['who'],row['range']) for row in current]
    assert json.loads(re.search(r'const budgets=(\[.*?\]);',field)[1])==[t['dur'] for t in current]
    def clock(t):
        return f'{t//60}:{t%60:02d}'
    start = 0
    for i, row in enumerate(current, 1):
        end = start + row['dur']
        assert start == row['offset'] and f'{clock(start)}–{clock(end)}' == row['range']
        assert row['who'] == ('Wang Ruifan' if i < 6 else 'Luo Weicheng')
        assert row['range'] in notes[i] and row['range'] in guide and row['who'] in notes[i]
        assert all(t in notes[i] for t in row['cues'] + row['src']), i
        for second, line in row['lines']:
            assert 0 <= second < row['dur'] and line in notes[i] and line in guide, i
        if i == 5:
            assert end == 230
        if i in (2, 7):
            film = row['video']
            assert start + film['start'] == (25 if i == 2 else 290)
            assert film['stop'] - film['start'] == 22 and film['stop'] < row['dur']
            assert film['name'] in notes[i] and film['name'] in guide
            assert (STUDY/film['name']).is_file()
        else:
            assert row['video'] is None
        start = end
    assert start == 567
    assert all(name in slides[12] for name in ('Wang','Luo','Team contributions'))
    def require(i, *values):
        for v in values:
            assert v in slides[i] and v in guide, (i, v)

    for i, row in enumerate(tables[5], 1):
        cells = load(ROOT/f'results/csv/real_e{i}.csv')
        assert row[1:] == [str(len(cells)), str(sum(math.isfinite(float(c['m2_foot_sliding'])) for c in cells))]
    require(5, '142', '94')
    standard = load(AUDIT/'e1_coverage.csv',level='L0_naive',proportion='standard')
    require(5, f"{mean(float(r['m2_H']) for r in standard):.3f} H",
            f"{float(next(r['m2_H'] for r in standard if r['motion']=='walk')):.3f} H")
    walk=load(STUDY/'checks/e1_fixed.csv',motion='walk',level='L4_full',window='standard')
    assert len(walk)==3 and all(f"{float(row['ankle_mm']):.2f}" in notes[5] for row in walk)
    for method in ('ankle', 'roll'):
        r, = load(STUDY/'pairs.csv', motion='walk', rig='Xbot', proportion='chibi',
                  frame_index='7', foot='Left', method=method)
        require(6, f"{float(r['drift_mm']):.2f}", f"{float(r['ankle_mm']):.2f}")
    hit = load(AUDIT/'surface_check.csv', weight_gt='0.5')
    assert len(hit) == 249
    require(10, '249', *(str(sum(int(r[k]) > 0 for r in hit)) for k in ('pairs_before', 'pairs_after')))
    soldier = [r for r in hit if (r['rig'], r['motion'], r['proportion']) == ('Soldier','walk','chibi')]
    assert len(soldier) == 25 and all(int(r['pairs_after']) for r in soldier)
    assert 'Slide_02_Transfer.mp4' in notes[2] and '22 s' in notes[2]
    assert all('three styles' not in t and 'three versions' not in t for t in slides.values())
    assert 'Slide_02_Transfer.mp4' in guide and 'portfolio_demo.mp4' not in guide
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
        require(8, str(count), *(f'{x:.2f}' for x in scores), f'{(1-scores[1]/scores[0]):.1%}')
    expected = []
    for rig in ('Xbot', 'Soldier'):
        for prop, label in [('standard', 'standard'), ('chibi', 'short'), ('longleg', 'long')]:
            data = load(STUDY/'surface.csv', rig=rig, motion='walk', proportion=prop)
            a, b = [next(row for row in data if row['method'] == mode) for mode in ('ankle','roll')]
            assert a['pairs'] == b['pairs']
            expected.append([rig+' '+label, a['pairs'], *(f"{float(row['sole_mm_per_pair']):.2f}" for row in (a,b))])
    assert tables[7] == expected
    require(2,'22','3,807')
    require(3,'0.438','0.470')
    for row,budget in zip(tables[10][2:], ['40','125'],strict=True):
        data=load(STUDY/'checks/mesh_guard.csv',budget_mm=budget)
        peak=max(float(r[side+'_mm']) for r in data for side in ['left','right'])
        assert row[1:]==[budget+' mm',f"{sum(int(r['post50'])>0 for r in data)} / 249",f"{peak:.2f} mm"]
    for budget, expected in [('40',25), ('125',0)]:
        case = load(STUDY/'checks/mesh_guard.csv',rig='Soldier', motion='walk',
                    proportion='chibi',budget_mm=budget)
        assert len(case) == 25 and sum(int(r['post50']) > 0 for r in case) == expected
    held=load(STUDY/'checks/holdout.csv',budget_mm='125')
    assert {r['motion'] for r in held if int(r['post50']) > 0} == {'Sprint'}
    require(10,f"{sum(int(r['post50'])>0 for r in held)} of {len(held)}")
    flight = load(STUDY/'checks/flight_transfer.csv', motion='run', method='envelope', target='standard')
    require(9, *(f"{float(r['retention_pct']):.1f}%" for r in flight))
    grid = load(AUDIT/'e4_frozen.csv')
    case, = load(STUDY/'checks/avatars.csv',avatar='AvatarSample_A',motion='Salsa_Dancing')
    require(11,case['frames'],f"{float(case['legacy_shoe_abs_mm']):.2f}")
    require(11,'30/121','38/121','29/121')
    assert 'frame 92' in notes[11]
    for avatar, selected, hit_count in [('A',92,30), ('B',50,38), ('C',92,29)]:
        rows = load(STUDY/f'checks/shoe_{avatar}.csv')
        assert [int(r['frame']) for r in rows] == list(range(30, 151))
        assert sum(int(r['triangle_pairs']) > 0 for r in rows) == hit_count
        assert int(rows[selected-30]['triangle_pairs']) == 0
        assert not any(int(row['triangle_pairs']) for row in rows if 74<=int(row['frame'])<=103 or
                       (avatar=='B' and 37<=int(row['frame'])<=55))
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
        assert score in notes[5] and score in guide
    assert grid[-1]['reach_max'] in notes[5] and grid[-1]['reach_max'] in guide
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

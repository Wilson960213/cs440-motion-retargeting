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
    with ZipFile(DOC / 'CS440_Defense.pptx') as z:
        assert z.testzip() is None
        for part, out in (('slide', slides), ('notesSlide', notes)):
            stem = f'ppt/{part}s/{part}'
            assert sum(bool(re.fullmatch(stem+r'\d+\.xml', n)) for n in z.namelist()) == 12
            for i in range(1, 13):
                xml = ET.fromstring(z.read(f'{stem}{i}.xml'))
                out[i] = words(xml)
                assert '\ufffd' not in out[i] and not re.search(r'\w\?\w', out[i]), (part, i)
                if part == 'slide':
                    rows = [[words(c) for c in r.findall('{*}tc')] for r in xml.findall('.//{*}tbl/{*}tr')]
                    if rows:
                        tables[i] = rows[1:]
    assert sorted(tables) == [5, 6, 9, 12]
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
        require(4, f"{float(r['drift_mm']):.2f}")
    hit = load(AUDIT/'surface_check.csv', weight_gt='0.5')
    assert len(hit) == 249
    require(7, '249', *(str(sum(int(r[k]) > 0 for r in hit)) for k in ('pairs_before', 'pairs_after')))
    soldier = [r for r in hit if (r['rig'], r['motion'], r['proportion']) == ('Soldier','walk','chibi')]
    assert len(soldier) == 25 and all(int(r['pairs_after']) for r in soldier)
    frame, = [r for r in soldier if r['frame'] == '6']
    for k in ('arm_faces_hit_before', 'arm_faces_hit_after'):
        assert frame[k]+' arm faces' in slides[7]
    assert '25 of 25' in slides[7]
    flight = load(STUDY/'checks/flight_transfer.csv', motion='run', method='envelope', target='standard')
    require(8, *(f"{float(r['retention_pct']):.1f}%" for r in flight))
    grid = load(AUDIT/'e4_frozen.csv')
    default, = [r for r in grid if (r['v'], r['h']) == ('0.008','0.035')]
    for row, r in zip(tables[9], (grid[0], default, grid[-1]), strict=True):
        assert [float(v) for v in row[1].split(' / ')] == [float(r['v']), float(r['h'])]
        assert row[2] == r['pairs'] and float(row[3]) == round(float(r['m2_H']),6)
        assert row[4] == f"{float(r['default_ankle_mm_per_pair']):.3f}"
        require(9, row[4])
    require(9, grid[-1]['reach_max'])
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

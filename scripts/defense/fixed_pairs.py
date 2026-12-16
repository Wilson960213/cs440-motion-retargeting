"""Rescore E1 ankles at exactly the same foot and time for each proportion."""
import csv
from pathlib import Path
from statistics import mean
import sys
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from review.evidence.audit_contact import load, rerun, pairs, lengths


def run():
    rows = load(ROOT / "results/csv/real_e1.csv")
    result = []
    for clip in dict.fromkeys(r['motion'] for r in rows):
        traces = {(r['proportion'], r['level']): rerun(r)[1] for r in rows
                  if r['motion'] == clip and r['level'] in ('L0_naive', 'L4_full')}
        assert len(traces) == 6 and len({len(t) for t in traces.values()}) == 1
        masks = [set(pairs(t)) for (p, level), t in traces.items() if level == 'L0_naive']
        for name, mask in [('standard', pairs(traces['standard', 'L0_naive'])),
                           ('intersection', sorted(set.intersection(*masks)))]:
            for (prop, level), trace in traces.items():
                mm = [d*1000 for d in lengths(trace, mask)]
                result.append(dict(motion=clip, window=name, proportion=prop, level=level,
                                   pairs=len(mask), ankle_mm=round(mean(mm), 6) if mm else '',
                                   evaluated_pairs=' '.join(str(i+1)+s[0] for i, s in mask)))
    out = ROOT / 'results/defense/checks/e1_fixed.csv'
    with out.open('w', encoding='utf8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=result[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(result)
    print('PASS', len(result), 'rows. Pair IDs give the one-based end frame and side.')


if __name__ == '__main__':
    run()

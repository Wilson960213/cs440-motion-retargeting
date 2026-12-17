"""Render the study section from the paired CSV. Keep HTML usable offline."""
import csv
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parents[1]


def section():
    with (ROOT/'results/defense/surface.csv').open(encoding='utf8') as file:
        cells = list(csv.DictReader(file))
    assert len(cells) == 48
    walks = [r for r in cells if r['motion']=='walk']
    def avg(method,field='sole_mm_per_pair'):
        values=[float(r[field]) for r in walks if r['method']==method]
        assert len(values)==6
        return mean(values)
    a,b=avg('ankle'),avg('roll')
    data=''
    for rig in ('Xbot','Soldier'):
        for prop in ('standard','chibi','longleg'):
            rows={r['method']:r for r in walks if r['rig']==rig and r['proportion']==prop}
            counts={int(r['valid']) for r in rows.values()}
            assert len(counts)==1
            vals=''.join(f'<td class="num">{float(rows[k]["sole_mm_per_pair"]):.2f}</td>' for k in ('raw','travel','ankle','roll'))
            data+=f'<tr><td>{rig}</td><td>{prop}</td><td class="num">{counts.pop()}</td>{vals}</tr>\n'
    n=sum(int(r['valid']) for r in walks if r['method']=='roll')
    runs=sum(int(r['valid']) for r in cells if r['method']=='roll' and r['motion']=='run')
    return f'''<div class="nobreak">
<h3>5.5 E5. How far does the sole move when the ankle stays fixed?</h3>
<p>During a step the foot rotates about the ankle. A fixed ankle can therefore leave a moving contact patch. Following the distinction between footplant constraints and motion quality in Kovar et al. [6], we test a moving anchor. We keep the same detector, root recovery, CCD and grounding for both locks.</p>
<p><b>Protocol.</b> We sample two rigs, two clips and three proportions at 24 fps with four methods (48 trials). We project CCD onto the world floor even when the rig has a rotated local frame. If scaling one axis would collapse a bone, E5 uses uniform local scaling to match the requested rest length. All E5 methods share those fixes. E1–E4 retain the original Xbot scaling to preserve the baseline.</p>
<p><b>Rolling anchor.</b> We freeze consecutive stance pairs from the uncorrected motion. On each foot we split foot and toe vertices with skin weight above 0.4 by vertex index parity. At the first frame of each pair, each subset contributes its lowest 12 mm. For even indices we track the horizontal change of each point relative to the ankle. We subtract the componentwise median change from the anchor, cap cumulative displacement at 50 mm and reset on release. Odd indices supply the score, the median horizontal distance each tracked point moves between frames. Each case averages its pair scores.</p>
<table>
<tr><th>Rig</th><th>Proportion</th><th class="num">Pairs</th><th class="num">Raw</th><th class="num">Travel</th><th class="num">Fixed ankle</th><th class="num">Rolling anchor</th></tr>
{data}</table>
<div class="tablecap"><b>Table 4.</b> Sole drift in mm per consecutive support pair during walking. Travel denotes L2. The two rightmost columns both include grounding. Each row uses the same frames across all four methods.</div>
<p><b>Trade-off.</b> Across {n} walking pairs, the equal-weight mean of six case means fell from {a:.2f} to {b:.2f} mm ({100*(1-b/a):.1f}%). The ankle can now move. Mean normalized ankle drift rose from {avg('ankle','ankle_m2'):.5f} to {avg('roll','ankle_m2'):.5f}. Relative end-effector error rose from {avg('ankle','ee_fraction'):.5f} to {avg('roll','ee_fraction'):.5f} of height. The split separates IDs only. Of 6,011 scored vertex observations, 1,016 were within 0.001 mm of a fit point at pair start. The windows lack human labels. Only {runs} running pairs qualified, all on standard rigs. We exclude running from the walking claim.</p>
</div>'''


def update(path):
    start,end='<!-- E5 begin -->','<!-- E5 end -->'
    html=path.read_text(encoding='utf8')
    before,after=html.split(start)
    tail=after.split(end)[1]
    path.write_text(before+start+'\n'+section()+'\n'+end+tail,encoding='utf8',newline='\n')


if __name__=='__main__':
    update(ROOT/'docs/cs440_final_report.html')

"""Recompute the E6–E8 comparison tables from the staged CSVs before printing."""
from pathlib import Path
import csv
from statistics import mean

OUT=Path(__file__).resolve().parents[1]/'results/defense/extension'


def load(stem):
    with (OUT/(stem+'.csv')).open(encoding='utf8') as f:
        return list(csv.DictReader(f))


def avg(data, field):
    return mean(float(r[field]) for r in data)


def table(headers, rows):
    head=''.join('<th>'+s+'</th>' for s in headers)
    data=''.join('<tr>'+''.join('<td>'+str(x)+'</td>' for x in row)+'</tr>' for row in rows)
    return '<table><tr>'+head+'</tr>'+data+'</table>'


def section():
    release=load('release')
    scored=load('rescore')
    cases=[]
    for key,label in zip(('0','1','2','3','center','fit'),
                         ('Hard release','Fade 1','Fade 2','Fade 3','Center only','Temporal fit')):
        block=[r for r in release if r['release']==key]
        assert len(block)==6
        cases.append([label,f"{avg(block,'sole_mm'):.3f}",f"{avg(block,'knee_rms'):.2f}",
                      f"{avg(block,'peak_deg'):.2f}",f"{100*avg(block,'ee_fraction'):.3f}%"])
    x=table(['Release rule','Drift (mm)','Knee RMS (°/frame²)','Mean peak (°/frame²)','Pose error'],cases)
    scores=[]
    for b in ('10','20','30'):
        groups=[[r for r in scored if r['band_mm']==b and r['method']==m] for m in ('ankle','roll','fit')]
        assert all(len(g)==6 for g in groups)
        a,r,f=[avg(g,'sole_mm') for g in groups]
        scores.append([b,sum(int(z["pairs"]) for z in groups[0]),f"{a:.2f}",f"{r:.2f}",f"{f:.2f}",f"{100*(1-r/a):.1f}%"])
    y=table(['Band (mm)','Pairs','Fixed ankle','Rolling','Temporal fit','Fixed to rolling drop'],scores)
    arms=[]
    for name,stem in [('Wide','arms_wide'),('Guarded','arms')]:
        block=load(stem)
        assert len(block)==12
        arms.append([name,sum(int(r['edited']) for r in block),f"{avg(block,'after_mm'):.2f}",
                     f"{avg(block,'skin_after_mm'):.2f}",f"{avg(block,'hand_shift_mm'):.2f}",
                     f"{max(float(r['max_hand_mm']) for r in block):.2f}"])
    arms.insert(0,['Original',0,f"{avg(block,'before_mm'):.2f}",f"{avg(block,'skin_before_mm'):.2f}",'0','0'])
    z=table(['Arm search','Edited frames','Bone depth','Skin depth','Mean hand shift','Max hand shift'],arms)
    return f"""
<p><b>Robustness check.</b> Changing only the scoring band from 12 mm to 6 or 24 mm gave reductions of 85.4% and 79.7%. All three settings reused the same support pairs. Changing which frames we counted had a much larger effect (Table 6).</p>
<div style="break-before:page" class="extension">
<h3>5.6 E6. Can we ease the release without losing contact?</h3>
<p>Inspired by the transition problem in [6], we compare six offline rules on the same six walks. The first four end the lock immediately or carry the last horizontal correction into one to three swing frames with a cosine fade. Centering subtracts the mean horizontal correction in each stance. Our temporal fit minimizes ‖x‖² + 2‖Δ²x‖², where x is the horizontal ankle correction and Δ² is the second frame difference. We allow one translation per stance and free adjustments within two swing frames of a stance. This preserves target increments inside stance. CCD and skin deformation can still change measured drift.</p>
{x}
<div class="tablecap"><b>Table 5.</b> Equal-weight means of six walks. Drift uses the 80 pairs in Table 4. Knee RMS pools second differences of both knee flexion angles within each clip at 24 fps. Mean peak averages the six absolute maxima. Pose error measures end-effector displacement relative to the hips as a fraction of height.</div>
<figure style="display:flex;align-items:center;gap:16px"><img style="width:50%" src="../results/defense/extension/knee.jpg" alt="Left-knee release on short-leg Soldier">
<figcaption><b>Figure 6.</b> Frame 6 of short-leg Soldier. Left-knee flexion falls from 59.3° to 31.1° on hard release. With the temporal fit it falls from 58.8° to 56.2°. This was the only case with a lower peak. Knee RMS and sole drift each fell in five cases, with small increases on standard Soldier. The fit raised average pose error. We have no viewer ratings.</figcaption></figure>
<h3>5.7 E7. How much does the choice of contact frames matter?</h3>
<p>To test sensitivity to the contact heuristic [7, 8], we select the rear and front 35% of each foot along the bind-pose ankle-to-toe axis. The floor is the tenth percentile over time of the lowest point across these four regions. On the standard rig a foot qualifies when either region lies within the specified band above that floor. We transfer the resulting frame pairs to all three proportions of that rig. Only the scoring windows change. We reuse the target poses and 12 mm sole measure.</p>
{y}
<div class="tablecap"><b>Table 6.</b> Sole drift in mm per pair, six equal-weight walking cases. At 20 mm we reuse 55 source pairs across three proportions. The drop from fixed to rolling is 5.8% here versus 84.6% on the original detection windows. The 71 shared pairs improved from 5.50 to 0.87 mm. The 94 source-only pairs worsened from 39.47 to 41.00 mm. Both timings are proxies.</div>
<h3>5.8 E8. How far should we move the hands?</h3>
<p>We test 249 frames from two rigs, two clips and three proportions. We score each outward upper-arm turn by peak arm-chain depth in the torso capsule plus 0.15 mm per degree. The wide search tries 0° to 12° in 3° steps. The guarded search tries 0°, 1°, 2°, 3°, 5°, 8° and 12°. It skips sides with mean skin depth below 0.01 mm and rejects hand shifts over 40 mm.</p>
{z}
<div class="tablecap"><b>Table 7.</b> Distances in mm. Bone depth uses the worst sample in each frame. Skin depth averages forearm and hand vertices with skin weight above 0.5, counting outside points as zero. Means weight 12 cases equally. Both measures use the same capsule, so a reduction cannot establish collision-free meshes or preserved gestures. A follow-up triangle-intersection check on selected forearm, hand and torso surfaces found intersecting frames in 114/249 before and 81/249 after at weight > 0.5 (111 to 73 at > 0.7); short-leg Soldier walking still intersected in all 25 frames.</div>
</div>
"""


def update_extension(path):
    a,b='<!-- Extension begin -->','<!-- Extension end -->'
    pre,rest=path.read_text(encoding='utf8').split(a)
    tail=rest.split(b)[1]
    path.write_text(pre+a+'\n'+section()+b+tail,encoding='utf8',newline='\n')

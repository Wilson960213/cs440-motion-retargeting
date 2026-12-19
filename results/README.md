# Evidence for the defense

## Interactive review and films

[Nailong Motion Lab](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-nailong/Nailong_Motion_Lab.html) · [Contact lab](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-nailong/CS440_Lab.html) · [Slide player](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-nailong/CS440_Stage.html). Download the HTML files before opening them. See [review instructions](../docs/README.md).

| Film | Use |
|---|---|
| [Original](demo/cs440_demo_every_body_dances.mp4) | [Group 23 render scripts and source frames](../demo/). The [review](demo/Every_Body_Dances_Review.html) concerns this earlier cut. |
| [104 seconds](demo/Every_Body_Dances_104s.mp4) | Standalone film with [Side Step](demo/Side_Step_BGM.mp3). [Regenerate the score](../scripts/defense/side_step.py). |
| [44 seconds](demo/Every_Body_Dances_44s.mp4) | Two 22-second sections for [slide 2](defense/Slide_02_Transfer.mp4) and [slide 7](defense/Slide_07_Sole.mp4). |

The 550-second rehearsal and the older transfer and contact videos preserve the previous timeline. The current [presenter notes](../docs/presenter.json) cover 567 seconds.


[Project home](../README.md) · [12 slides](../docs/CS440_Defense.pptx) · [A4 report](../docs/cs440_final_report.pdf) · [How to rerun](../scripts/README.md)

## Which number belongs to which experiment?

E1–E4 include 142 executions over 94 distinct configurations. Some E1, E3 and E4 settings repeat E2. The baseline metric m2 sums horizontal ankle movement during consecutive stance pairs and divides by body height. The E5 and E7 values are millimetres of sole drift **per pair**. They have different units and denominators.

| Study | Primary evidence | Interpretation |
|---|---|---|
| E1 · proportions | [45 Xbot trials](csv/real_e1.csv) · [fixed pairs](defense/checks/e1_fixed.csv) | Short and long legs are synthetic bone scales. Running has no consecutive stance pairs at those two scales. Keep m2 undefined. |
| E2 · stages | [75 trials](csv/real_e2.csv) | Compare cumulative steps L0–L4. L4 fits the lowest foot vertex, so a near-zero height error follows from its definition. |
| E3 · lock strength | [10 trials](csv/real_e3.csv) | One short-leg walk with different strengths. |
| E4 · thresholds | [12 trials](csv/real_e4.csv) · [frozen window](../review/evidence/e4_frozen.csv) | Inspect coverage and reach alongside the ankle score. |
| E5 · rolling contact | [Cases](defense/surface.csv) · [frame pairs](defense/pairs.csv) · [video](defense/contact.mp4) | Average within each of six walking cases first. Then give each case equal weight. 80 target-selected pairs give 7.87 → 1.21 mm. |
| E6 · temporal fit | [Case means](defense/extension/release.csv) · [per-leg traces](defense/extension/legs.csv) | Knee RMS falls from 7.69 to 6.83°/frame². Position deviation rises from 0.319% to 0.435% of height. |
| E7 · window sensitivity | [Source windows](defense/extension/rescore.csv) · [overlap](../review/evidence/overlap.csv) | Use the 20 mm band. 165 source-selected pairs give 24.41 → 23.01 mm. The 71 shared pairs improve, the 94 source-only pairs worsen slightly. |
| E8 · arm clearance | [Capsule cases](defense/extension/arms.csv) · [sampled frames](defense/extension/arm_frames.csv) | Capsule depth changes from 3.34 to 1.26 mm. Triangle intersection counts answer a separate question. |
| E9 · running | [Summary](defense/checks/flight_transfer.csv) · [frame data](defense/checks/flight_frames.csv) | 94.4% for Xbot and 94.6% for Soldier measure how much mean source height survived on selected airborne frames. |
| E10 · mesh checks | [Wrist budgets](defense/checks/mesh_guard.csv) | For 40 and 125 mm wrist limits, the selected regions intersect on 74 and 0 of 249 frames respectively. |
| E11 · held-out motions | [Frozen settings](defense/checks/holdout.csv) | At 125 mm, 3 of 183 frames still have hits. All three are in Sprint. |
| E12 · transfer | [45 cases](defense/checks/avatars.csv) · [A](defense/checks/shoe_A.csv) · [B](defense/checks/shoe_B.csv) · [C](defense/checks/shoe_C.csv) | 3 original avatars × 15 clips. The shoe and shin audit covers salsa frames 30–150. A, B and C have 30, 38 and 29 hit frames out of 121 each. The [opening](defense/transfer.mp4) uses frames 74–103. |

## Trace the visuals

- **Slides 2 and 11.** [Frame 92](portfolio/source_target.jpg) shows Avatar A. The shoe gap on that frame falls from 55.19 mm to zero. The mean original gap is 51.43 mm across 121 frames. At frame 70, 67 pairs of shin triangles intersect. Moving the whole character vertically leaves that intersection unchanged.
- **Slides 6 and 7.** In [pairs.csv](defense/pairs.csv), filter Xbot, walk, chibi, left foot, zero-based frame index 7. This means the transition from displayed frame 7 to 8. The video gives the single transition and one eight-pair walk. The slide 7 table shows all six walks.
- **Interactive follow-up.** [Knee and contact lab](defense/extension/CS440_Lab.html) needs [showcase.mp4](defense/extension/showcase.mp4) beside it. [Five-level probe](defense/probe/CS440_Contact_Lab.html) and [window audit](../review/CS440_Window_Check.html) answer different questions.

- **Geometry checks.** [Pose lengths](defense/checks/geometry/segments.csv) and [point overlap](defense/checks/geometry/pairs.csv) back up the report and Q&A. In 80 frame pairs, 1,016 of 6,011 scored observations were within 0.001 mm of a fit point at the start of the pair.

## Earlier outputs

| Location | What it contains |
|---|---|
| [csv](csv/) and [figures](figures/) | The measured GLB results start with `real_`. Files named `results_e*.csv` belong to the procedural fallback. |
| [blender_real](blender_real/) | Historical 30 fps root-grounding demo. Use the [Xbot](blender_real/xbot/) and [Soldier](blender_real/soldier/) subfolders for paired results. Older top-level images remain inputs to the report and archived slides. |
| [blender](blender/) and [demo](demo/) | Procedural skeleton fallback. |
| [blender_anime](blender_anime/) and [portfolio](portfolio/) | Animation showcase, source comparison and exploratory stills. The [15 s archive](portfolio/archive/) includes edited proportions. The stage uses only the original avatars. |
| [review](../review/) | Preserved independent review snapshot and its checksums. The [current resolution list](../docs/closeout.md) records later changes. |

Keep observer exports outside the tracked results. No independent human contact labels or classroom results are included.

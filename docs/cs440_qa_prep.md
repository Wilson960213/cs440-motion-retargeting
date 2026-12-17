# CS440 final presentation — runbook & Q&A prep

## Current presentation · slides 1, 2, 7, 9 and 12

- **Which characters did you test?** The opening shows original VRoid samples A and B following the same Mixamo salsa. E12 checks 15 clips on each of A, B and C. We measured ankle and sole drift separately on Xbot and Soldier. 中文提示：台上展示两人，迁移检查三人，鞋底滑动另用两副测试骨架。
- **Why test long legs?** They reverse the failure. Short legs float, long legs sink. 中文提示：长腿只用于检验反方向的比例误差。
- **Is the video a browser demo?** Blender renders the target. The source skeleton comes directly from the Mixamo file. The web player is a separate interactive example. 中文提示：先看原始关节和实际角色同动，再看原版 B 跳同一段舞。网页只作回放备选。
- **Does the shoe fit prove success?** No. On A's salsa, invisible trousers created a 51.43 mm gap. Fitting shoe vertices fixes height on selected frames. Sliding and motion quality require other tests. 中文提示：拟合值不能证明接触判断准确。
- **Did you solve collisions?** At the original wrist limit 74 of 249 frames still intersect. At 125 mm the selected regions clear, at a cost of up to 107.04 mm. Three of 183 held-out frames still intersect. 中文提示：旧 E8 的 25/25 和新增 E10 的 0/25 属于不同位移预算。


**Slot:** Day 2 (Dec 18, 2026), 15:30–18:20 · Group 23 · order 19 (Luo Weicheng, Wang Ruifan listed).
**Report deadline:** Dec 20, 2026, 23:59 UTC+8 (slides + A4 document + optional demo video; one set per group; Dropbox link from the Moodle announcement).

## 9:10 rehearsal with 0:50 spare in a ten-minute slot (12 slides)

| Slide | Content | Time |
|---|---|---|
| 1 | Title | 0:25 |
| 2 | Mixamo to VRoid, including the 7 s transfer clip | 0:45 |
| 3 | E1 height errors on synthetic Xbot proportions | 1:00 |
| 4 | Two-bone IK and a rolling target | 0:40 |
| 5 | Protocol, assets, metrics | 0:45 |
| 6 | E1 ankle drift on native and fixed windows | 0:45 |
| 7 | E8, E10 and E11 wrist limits and remaining intersections | 0:40 |
| 8 | E2 grounding and E9 source height | 0:45 |
| 9 | E12 transparent clothing and shoe height | 0:40 |
| 10 | E5 and E7 timing comparison, including the 20 s film | 1:30 |
| 11 | Temporal fitting and pose cost | 0:50 |
| 12 | E7 shared and source-only pairs | 0:25 |

Speaker notes are embedded in `docs/CS440_Defense.pptx` (View → Notes / presenter view).

Use [the timed bilingual guide](defense_guide.md). At 0:30 on slide 2 play `transfer.mp4` from the offline package for 7 seconds. On slide 10 switch to [contact.mp4](../results/defense/contact.mp4), then return to the slide. The older root-height clips mentioned below use a milder cartoon shape at 30 fps.

## Follow-up experiments

- Why two percentages? We score the same fixed and rolling poses on two sets of walking windows. The ankle detector gives 84.6% over 80 pairs. Reusing the standard rigs' 20 mm windows gives 5.8% over 165 pairs. Both estimates depend on inferred timing.
- Why keep the fit optional? Knee RMS falls in five of six cases, but mean end-effector error rises. Peak knee change drops in just one case.
- Can the arm adjustment preserve a hug? Only an explicitly protected contact can be skipped. The capsule test alone cannot infer intent.
- [Frame inspector](../results/defense/extension/CS440_Lab.html) and [extended film](../results/defense/extension/showcase.mp4) are for Q&A. The first 18 seconds of the extended film repeat the main demonstration.

## Likely questions — short answers

- **Isn't m2 ≈ 0 at L3/L4 by construction?** Yes — m2 is measured at the ankle
  the lock pins. We state this in the report (Section 6). L3 still has informative
  m3 (0.0360 m) and m4 (0.0028); at L4, m3 is zero by construction too (the root
  is set from the lowest foot vertex), so L4 is judged by m4 and by the
  definitional grounding correction. E3 is about lock strength, not m3.
- **How exactly is m2 defined?** For each foot, horizontal ankle (Foot bone head)
  displacement is summed over consecutive detected support-frame pairs, divided
  by character height H, then averaged over clips with at least one such pair.
  A clip with no consecutive stance pair has no defined value. It is not an
  average displacement per stance frame.
- **How many independent experiments is "142"?** 142 runs over 94 distinct
  configurations: E1's 45 are contained in E2's 75, E3 adds 8, E4 adds 11.
  The runs are deterministic and share clips, so they are not 142 independent
  samples.
- **What about E4 coverage?** The strictest gate (0.002, 0.02) has just 1 pair
  with m2 = 0, but on the 8 fixed pairs selected by the default gate the same
  result averages 11.074 mm of ankle motion per pair (0.032 mm at the default
  gate). Coverage must be reported with m2 (`review/evidence/e4_frozen.csv`).
- **Why does E2 call L1 "normalized" if it's a root shift?** In the real pipeline
  the target proportions are applied when `Character(...)` is built, for every
  level (`height_m` is identical across L0/L1/L4 within a clip and proportion).
  `L1_normalized` (historical CSV label) therefore adds only the constant
  root-height shift `(leg_scale − 1)·mean hip height`; proportions are read across
  the three proportion columns, not from an L0→L1 ablation.
- **Why is penetration not improved?** m1 is arm-into-torso only and is driven by
  proportions: chibi's shortened arms (×0.6) end beside the pelvis, inside the
  0.1705 m capsule (0.0558 m vs 0.0111 m standard). No stage moves the arms, so
  m1 is flat across L0/L1/L4 on purpose. E8 measures the depth relative to a capsule. A separate check counts mesh intersections. Leg–leg collisions remain untested.
- **The proposal promised Blender built-in two-bone IK constraints.** Our solver
  is a hand-written iterative two-bone CCD written into pose channels — same
  purpose, not a Blender IK constraint. Stated explicitly in the report and README.
- **What is new compared with Gleicher 1998 / Popović & Witkin 1999?** Not a new
  IK solver. Contribution: a reproducible real-asset pipeline (bpy), a four-metric
  protocol using joint tracks, a torso capsule and foot vertices, a 142-run (94 distinct configurations)
  E1–E4 study with a cumulative ablation, and an honest map of what the metrics
  cannot see.
- **Did you run the proposal's jumping, turning or waving?** No. The controlled
  study uses walk, run and three stationary clips available on the Xbot rig;
  those actions were not quantified. E12 separately measures transfer and shoe height on three original VRoid samples.
- **Does E8 remove mesh intersections?** No; it reports capsule depth. A follow-up
  triangle-intersection check on selected forearm, hand and torso surfaces (249
  frames) found intersections in 114 frames before and 81 after at weight > 0.5
  (111 -> 73 at > 0.7); short-leg Soldier walking still intersected in all 25
  frames (`review/evidence/surface_check.csv`).
- **Why does the older grounding demo say 0.37 m while E1 says 0.438 m?** Different chibi sets:
  E1 uses `config/proportions.json` (legs ×0.5, torso ×0.55, head ×1.9); the demo
  uses the milder measured world factors (legs ×0.55, arms ×0.74, head ×1.38).
- **Why is E1's L1 residual 0.0678 m while the demo's constant shift leaves
  0.0090 m?** They are different corrections on different targets: E1's L1 is the
  anthropometric shift `(leg_scale − 1)·mean hip height` on the harsher E1 chibi
  (legs ×0.5), averaged over five clips; the demo's constant shift is the optimal
  mean of the per-frame foot lows on the milder demo chibi (legs ×0.55), walk
  only. E1's residue mixes a clip-dependent constant offset with per-frame
  variation; the demo's 0.9 cm shows the per-frame variation alone.
- **Why is `run` NaN in some cells?** `run` is 17 frames at 24 fps; at the default
  thresholds the chibi stance mask is 0L/4R (2/3 on long-leg) with no consecutive
  stance pair, so m2 is undefined for 6 E1 cells and excluded from the means —
  undefined. Longer clips and finer sampling deserve a separate test. E4 varied thresholds on walking only.
- **Why is m4 exactly 0 through L0–L2?** The L1 constant root shift and the L2
  recovered travel are rigid translations of the same pose, so all offsets are
  preserved bit-for-bit. Only the lock (L3) bends the pose: m4 0.0028 =
  0.0008 rad rotation + 0.0020 normalized end-effector shift.
- **Why use two pipelines?** E1–E4 vary Xbot proportions under controlled conditions. The walking study adds Soldier. The avatar study maps 22 joints onto VRoid, including rest-pose alignment. E12 checks rotation transfer and shoe height on 3,807 frames. We have no equivalent six-walk drift result for VRoid.
- **How do you know two demo characters are the same clip?**
  `scripts/verify_pose_match.py` compares 12 bone world positions at frames
  0/9/20: coordinates are rounded to 5 decimals before the difference, and the
  result is agreement within 1e-5 m on both Xbot and Soldier (it prints 0.000000).
- **Reproducibility / cost.** Configs in `config/`, driver
  `experiments/run_real_experiments.py all`, fixed frames and seed; 142 runs
  over 94 distinct configurations in about 85 s headless on CPU (`bpy 5.1.2`,
  Python 3.13). All CSVs and figure scripts are in the repo;
  `docs/defense.mjs` builds the current deck using the environment in xx.md, stage 21. `docs/build_report.py` rebuilds the PDF with Chrome.
- **What explains the E4 spike?** The loosest gate includes 22 pairs. The peak horizontal reach ratio is 1.0722. Both coverage and reach change. We lack independent labels to establish false locks.
- **Is 0.210 H the walk score?** Standard Xbot has a five-clip mean of 0.210 H. Walking alone scores 0.786 H. The other two means cover four clips.
- **Where does the window effect come from?** Both rules share 71 pairs (5.50 to 0.87 mm). The extra 94 source-only pairs get slightly worse (39.47 to 41.00 mm). Each case has equal weight.
- **Does the E1 reduction survive identical timing?** Standard-walk timing gives L4 drift of 0.04, 19.35 and 32.45 mm per pair. All three masks share only two pairs. Neither choice resolves the lack of labels.
- **What do 94.4% and 94.6% mean?** E9 transfers the source height on sustained gaps without support. We divided the mean transferred height by the mean original height on the same high frames. This cannot measure classification accuracy.
- **Can the source cues disagree?** Yes. At Xbot walk frame 20 the foot is 7.56 mm above zero and the support detector fires. We retain both flags and suppress lift.
- **What about tuning?** At limits of 25, 50 and 75 mm the mean drift was 2.204, 1.208 and 1.137 mm per pair. A temporal weight of 8 reduced knee RMS to 6.48 degrees per frame squared but raised end-effector error to 0.624% of height. These are in-sample checks.
- **Is the film a live solver?** We prepared the comparison offline from Blender poses and deformed surfaces. The interactive lab replays results. The separate browser viewer changes avatar proportions and root height in real time.

### Why did the shoes look like one foot on slide 9?

The old still showed salsa frame 70. On Avatar A, 67 left–right shin triangle pairs intersected. We now show frame 92, from the same camera before and after grounding. At that instant the lowest sole moved from 55.19 mm above the floor to zero. The mean original gap across all 121 frames was 51.43 mm.

**Does grounding also fix leg collisions?** No. Both legs move up or down together, so the distance between them stays the same. A separate check found left–right surface intersections in 30 of 121 frames for A and 38 of 121 for B. We checked shoes and the lower part of the shins only. We did not estimate penetration depth.

**中文提示**　旧图第 70 帧相交的是左右小腿，67 指三角面配对数。新图第 92 帧和封面 B 的第 50 帧在该局部检查中均无命中。它们说明鞋底如何落地。全段计数包含有问题的帧，原视频也保留了这些动作。不要把 E8 的手臂实验和这里的双腿问题混在一起。

[Avatar A](../results/defense/checks/shoe_A.csv) · [Avatar B](../results/defense/checks/shoe_B.csv)

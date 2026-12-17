# Group 23 · 答辩追问

[六页备用课件](CS440_QA.pptx)　[问答 PDF](CS440_QA.pdf)　[主讲稿与计时](defense_guide.md)

## 1. Can a locked ankle still slide?

脚踝锁住了，鞋底为什么还会滑？

On frames 7 and 8 of the short-leg Xbot walk, the ankle moved 0.07 mm. The sole still rotated around it. Moving the ankle 12.28 mm in the opposite direction cut sole drift to 1.44 mm for this pair.

踝点和鞋底点相距一段距离，脚绕踝旋转时鞋底仍会位移。短腿 Xbot 左脚第 7 到 8 帧，固定踝移动 0.07 mm，鞋底滑移 14.09 mm。允许踝移动 12.28 mm 后，鞋底滑移为 1.44 mm。

依据　results/defense/pairs.csv, Xbot walk, chibi, Left, frame_index 7.

## 2. Why does the gain fall to 5.8%?

为什么换个窗口，84.6% 就降到 5.8%？

Target timing selects 80 pairs. At 20 mm, source timing selects 165. We kept the poses fixed and weighted the six walks equally. Drift fell from 5.50 to 0.87 mm on the 71 shared pairs. It rose from 39.47 to 41.00 mm on the 94 extra source pairs.

动作完全相同。目标判断选 80 对，源骨架按 20 mm 门限选 165 对。共有 71 对改善，源独有的 94 对略变差，另有 9 对只在目标窗口。两套判断都需要人工接触标签验证。

依据　Report Tables 4 and 6, review/evidence/overlap.csv.

## 3. Are the test vertices independent?

奇偶顶点能算独立验证吗？

We fit even IDs and score odd IDs in a 12 mm band. We cap cumulative anchor motion at 50 mm. At the start of a pair, 16.9% of scored observations lay within 0.001 mm of a fit point. We still need contact labels on unseen clips.

编号分开可防止直接拿同一编号评分。每帧对起点有约 16.9% 的评分点与拟合点几何重合，仍共享同一张蒙皮。不能把顶点数作为独立样本量。

依据　scripts/defense/geometry_audit.py, pairs.csv from the geometry audit.

## 4. Do the scaled bones keep their length?

短腿模型的骨长是恒定的吗？

The short-leg setting requests 0.50 in the rest pose. A nonuniform parent scale stretches the rotated shin as the knee bends. We measured the knee-to-ankle distance in each uncorrected walk frame. A rigid rig would need a separate test with fixed lengths.

这是姿态骨骼缩放实验。父骨非均匀缩放会影响转动中的子骨。Xbot 左小腿的逐帧长度比在 0.588 与 0.952 之间。要验证刚性比例，应单独改变静止骨架并逐帧检查骨长。

依据　Report section 3, scripts/defense/geometry_audit.py, segments.csv.

## 5. What does zero overlap mean here?

开发集零命中是否代表不再穿模？

At a 125 mm wrist limit, the selected arm and torso surfaces cleared all 249 development frames. Peak wrist shift reached 107.04 mm. Sprint retained 3 hits in 39 frames. Idle had none in 144. The test excludes other body regions and cannot identify deliberate touches.

分母拆开看，Sprint 为 3/39，Idle 为 0/144。开发集放宽手腕预算后局部无相交，代价是可能破坏握手、抱臂等有意接触。

依据　Report Table 8, results/defense/checks/mesh_guard.csv and holdout.csv.

## 6. What transferred to the VRoid avatars?

跨角色验证做到了哪一步？

We mapped 22 joint rotations and scaled hip travel. Using visible shoes instead of hidden clothing reduced A’s mean gap from 51.43 mm to below 0.1 mm. Shins or shoes still intersected in 30, 38 and 29 of 121 Salsa frames on A, B and C. The six walking tests used Xbot and Soldier.

原版角色做旋转迁移和可见鞋底落地。51.43 mm 来自旧落地算法。平移整个角色无法分开相交的双腿。六组步行上的滚动收益没有在 VRoid 上验证。

依据　Report Table 8. results/defense/checks/avatars.csv and shoe_A/B/C.csv.

## Further questions — short answers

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

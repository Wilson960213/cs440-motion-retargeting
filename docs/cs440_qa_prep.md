# CS440 final presentation — runbook & Q&A prep

**Slot:** Day 2 (Dec 18, 2026), 15:30–18:20 · Group 23 · order 19 (Luo Weicheng, Wang Ruifan listed).
**Report deadline:** Dec 20, 2026, 23:59 UTC+8 (slides + A4 document + optional demo video; one set per group; Dropbox link from the Moodle announcement).

## 9:10 rehearsal with 0:50 spare in a ten-minute slot (12 slides)

| Slide | Content | Time |
|---|---|---|
| 1 | Title | 0:25 |
| 2 | Problem (3 artifacts, 0.438 m callout) | 0:45 |
| 3 | Method: L0–L4 pipeline | 1:00 |
| 4 | What is actually implemented | 0:40 |
| 5 | Protocol, assets, metrics | 0:45 |
| 6 | E1 sliding | 0:45 |
| 7 | E1 grounding + penetration | 0:40 |
| 8 | E2 ablation | 0:45 |
| 9 | E3 + E4 | 0:40 |
| 10 | E5 sole drift, including the 20 s film | 1:30 |
| 11 | Temporal fitting and pose cost | 0:50 |
| 12 | Timing sensitivity and arm clearance | 0:25 |

Speaker notes are embedded in `docs/CS440_Defense.pptx` (View → Notes / presenter view).

Use [the timed bilingual guide](defense_guide.md). On slide 10 switch to [contact.mp4](../results/defense/contact.mp4), then return to the slide. The older root-height clips mentioned below use a milder cartoon shape at 30 fps.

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
  m1 is flat across L0/L1/L4 on purpose. Leg–leg and mesh–mesh collision are
  future work.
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
  those actions were not quantified. The VRoid showcase clips (AvatarSample
  A/B/C) are illustrative only and excluded from E1–E8.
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
  undefined, not zero. Fix: sub-frame sampling or a longer crop; loosening the
  threshold is exactly what E4 shows corrupts the metric (0.016/0.05 → 0.0679).
- **Why is m4 exactly 0 through L0–L2?** The L1 constant root shift and the L2
  recovered travel are rigid translations of the same pose, so all offsets are
  preserved bit-for-bit. Only the lock (L3) bends the pose: m4 0.0028 =
  0.0008 rad rotation + 0.0020 normalized end-effector shift.
- **Why the E1–E4 pipeline uses Mixamo GLBs, not VRoid VRMs.** The bpy pip
  wheel ships no VRM importer and VRoid VRMs use a different skeleton
  (`J_Bip_*`), while the metrics pipeline is wired to `mixamorig:*`; the
  Mixamo-standard GLBs (`Xbot.glb`, `Soldier.glb`) exercise the same
  `mixamorig:*` skeleton and are real skinned meshes. CesiumMan has its own
  bone names and was only surveyed. VRoid avatars do appear in the visual
  anime showcase (§1c of the README), imported via a `.glb` copy of the VRM.
- **How do you know two demo characters are the same clip?**
  `scripts/verify_pose_match.py` compares 12 bone world positions at frames
  0/9/20: coordinates are rounded to 5 decimals before the difference, and the
  result is agreement within 1e-5 m on both Xbot and Soldier (it prints 0.000000).
- **Reproducibility / cost.** Configs in `config/`, driver
  `experiments/run_real_experiments.py all`, fixed frames and seed; 142 runs
  over 94 distinct configurations in about 85 s headless on CPU (`bpy 5.1.2`,
  Python 3.13). All CSVs and figure scripts are in the repo;
  `docs/build_slides.py` rebuilds the E1–E4 base deck (needs `python-pptx` +
  `Pillow`, both in requirements.txt) and `docs/build_report.py` rebuilds the PDF
  (needs Chrome).
- **What explains the E4 spike?** The loosest gate includes 22 pairs. The peak horizontal reach ratio is 1.0722. Both coverage and reach change. We lack independent labels to establish false locks.
- **Is 0.210 H the walk score?** Standard Xbot has a five-clip mean of 0.210 H. Walking alone scores 0.786 H. The other two means cover four clips.
- **Where does the window effect come from?** Both rules share 71 pairs (5.50 to 0.87 mm). The extra 94 source-only pairs get slightly worse (39.47 to 41.00 mm). Each case has equal weight.

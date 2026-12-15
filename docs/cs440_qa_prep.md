# CS440 final presentation — runbook & Q&A prep

**Slot:** Day 2 (Dec 18, 2026), 15:30–18:20 · Group 23 · order 19 (Luo Weicheng, Wang Ruifan listed).
**Report deadline:** Dec 20, 2026, 23:59 UTC+8 (slides + A4 document + optional demo video; one set per group; Dropbox link from the Moodle announcement).

## Suggested 10-minute timing (12 slides)

| Slide | Content | Time |
|---|---|---|
| 1 | Title | 0:30 |
| 2 | Problem (3 artifacts, 0.438 m callout) | 1:15 |
| 3 | Method: L0–L4 pipeline | 1:15 |
| 4 | What is actually implemented | 1:15 |
| 5 | Protocol, assets, metrics | 1:00 |
| 6 | E1 sliding | 1:00 |
| 7 | E1 grounding + penetration | 1:00 |
| 8 | E2 ablation | 1:00 |
| 9 | E3 + E4 | 0:50 |
| 10 | Real-model demo | 0:50 |
| 11 | Limitations | 0:50 |
| 12 | Conclusion | 0:30 |

Speaker notes are embedded in `docs/cs440_final_slides.pptx` (View → Notes / presenter view).

## Likely questions — short answers

- **Isn't m2 ≈ 0 at L3/L4 by construction?** Yes — m2 is measured at the ankle
  the lock pins. We state this in the report (Section 6). For L3/L4 read m3, m4
  and the E3 strength sweep instead; E3 shows the lock strength scales sliding
  smoothly (0.0642 → 0.0002) rather than being a free 0.
- **Why is penetration not improved?** m1 is arm-into-torso only and is driven by
  proportions: chibi's shortened arms (×0.6) end beside the pelvis, inside the
  0.1705 m capsule (0.0558 m vs 0.0111 m standard). No stage moves the arms, so
  m1 is flat across L0/L1/L4 on purpose. Leg–leg and mesh–mesh collision are
  future work.
- **The proposal promised Blender built-in two-bone IK constraints.** Our solver
  is a hand-written analytic two-bone CCD written into pose channels — same
  purpose, not a Blender IK constraint. Stated explicitly in the report and README.
- **What is new compared with Gleicher 1998 / Popović & Witkin 1999?** Not a new
  IK solver. Contribution: a reproducible real-asset pipeline (bpy), a four-metric
  protocol on the deformed skinned mesh, a 142-cell E1–E4 study with a cumulative
  ablation, and an honest map of what the metrics cannot see.
- **Why does the demo say 0.37 m while E1 says 0.438 m?** Different chibi sets:
  E1 uses `config/proportions.json` (legs ×0.5, torso ×0.55, head ×1.9); the demo
  uses the milder measured world factors (legs ×0.55, arms ×0.74, head ×1.38).
- **Why is `run` NaN in some cells?** `run` is 17 frames at 30 fps; at the default
  thresholds the chibi stance mask is 0L/4R (2/3 on long-leg) with no consecutive
  stance pair, so m2 is undefined for 6 E1 cells and excluded from the means —
  undefined, not zero. Fix: sub-frame sampling or a longer crop; loosening the
  threshold is exactly what E4 shows corrupts the metric (0.016/0.05 → 0.0679).
- **Why is m4 exactly 0 through L0–L2?** A proportion change and a recovered
  root trajectory are rigid translations of the same pose, so all offsets are
  preserved bit-for-bit. Only the lock (L3) bends the pose: m4 0.0028 =
  0.0008 rad rotation + 0.0020 normalized end-effector shift.
- **Why VRM/VRoid wasn't used.** The bpy pip wheel ships no VRM importer and
  VRM→GLB conversion is an external step; the Mixamo-standard GLBs (`Xbot.glb`,
  `Soldier.glb`) exercise the same `mixamorig:*` skeleton and are real skinned
  meshes. CesiumMan has its own bone names and was only surveyed.
- **How do you know two demo characters are the same clip?**
  `scripts/verify_pose_match.py` compares 12 bone world positions at frames
  0/9/20: max deviation 0.000000 m on both Xbot and Soldier.
- **Reproducibility / cost.** Configs in `config/`, driver
  `experiments/run_real_experiments.py all`, fixed frames and seed; 142 cells in
  about 85 s headless on CPU (`bpy 5.1.2`, Python 3.13). All CSVs and figure
  scripts are in the repo; `docs/build_slides.py` rebuilds the deck.
- **Threshold cliff in E4?** With v=0.016, h=0.05 the velocity gate admits swing
  frames (stance mask grows to 16/13 of 48), the lock pins an airborne foot and
  m2 jumps to 0.0679 — two orders of magnitude. Default 0.008/0.035 sits just
  before the cliff. That is why the threshold was not loosened for `run`.

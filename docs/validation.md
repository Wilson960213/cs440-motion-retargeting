# Additional checks for the defense

The original E1–E8 CSVs remain the baseline. The new measurements live in [results/defense/checks](../results/defense/checks/). These are repeated measures on existing clips. No independent contact labels or preference ratings were collected.

## E1. What happens on the same walk pairs?

We used the 22 pairs from standard Xbot at L0 for every walk. Each pair specifies a foot and the two frame indices. L4 uses each target's own mask for solving. We changed only the scoring mask, and report mean distance in millimetres per pair separately from m2.

| Walk | Own pairs | L0 on 22 pairs | L4 on 22 pairs | L4 on 2 common pairs |
|---|---:|---:|---:|---:|
| Standard | 22 | 63.99 | 0.04 | 0.021 |
| Short legs | 8 | 35.70 | 19.35 | 0.014 |
| Long legs | 13 | 94.26 | 32.45 | 0.027 |

Only the right foot at frames 1–2 and the left foot at 16–17 qualify in all three walks. A window chosen from the standard rig may include swing for a different body. Run has no common pair. [All five clips](../results/defense/checks/e1_fixed.csv) use blank cells for undefined distances. The pair IDs name the one-based end frame and foot. Run `python scripts/defense/fixed_pairs.py` to replay the 30 L0/L4 cells and score both masks.

## E9. Preserving source clearance

At each time t, let z be the lowest foot vertex of the standard source in metres. We take the source support mask before editing any target. When either foot registers support, or when z exceeds 5 mm for only a single isolated frame, the requested clearance is zero. Otherwise let u = clamp((z − 0.005) / 0.015, 0, 1). We target max(0, z) × u² × (3 − 2u). After horizontal IK we translate the root by the target minus the measured foot minimum. `source_clearance` is opt-in, validates frame alignment and accepts optional per-frame source support overrides. The original L4 default remains unchanged.

We tested two rigs, two actions and three proportions with and without this option. On each standard run, we measured mean clearance on frames with raw z above 5 mm, including any conflicts with the source support flag. This is a transfer test that explicitly uses the source height. It cannot establish the true contact phase. We reuse the same source over three proportions and count source frames once.

| Run at 24 fps | Source frames above 5 mm | Mean source height | L4 | With height transfer | Ratio |
|---|---:|---:|---:|---:|---:|
| Xbot | 8 of 17 | 38.289 mm | 0.000 mm | 36.134 mm | 94.4% |
| Soldier | 6 of 17 | 38.973 mm | 0.000 mm | 36.866 mm | 94.6% |

On Xbot walk, frames 8 and 20 exceed 5 mm. Only frame 20 also satisfies the support test. Both peaks are isolated. The new rule suppresses both. This can also suppress genuine very short flights. Inspect [per-frame flags](../results/defense/checks/flight_frames.csv) before interpreting the result. Independent tests should cover longer jumps and deliberately uneven terrain.

## Sensitivity of foot and knee corrections

The same six walking cases each have equal weight. All eight settings score the original test vertices within 12 mm of the lowest point, with the same 80 support pairs. We varied one parameter at a time. Changing the fitting region differs from changing the scoring region in Table 6.

| Fit region (mm) | Limit (mm) | Temporal weight | Sole drift (mm/pair) | Knee RMS (degrees/frame²) | End-effector error (% height) |
|---:|---:|---:|---:|---:|---:|
| 6 | 50 | 0 | 1.231 | 7.70 | 0.321 |
| 12 | 50 | 0 | 1.208 | 7.69 | 0.319 |
| 24 | 50 | 0 | 1.349 | 7.64 | 0.316 |
| 12 | 25 | 0 | 2.204 | 7.64 | 0.317 |
| 12 | 75 | 0 | 1.137 | 7.70 | 0.319 |
| 12 | 50 | 0.5 | 1.007 | 7.32 | 0.339 |
| 12 | 50 | 2 | 1.085 | 6.83 | 0.435 |
| 12 | 50 | 8 | 1.727 | 6.48 | 0.624 |

A weight of 0.5 produced the smallest mean sole drift among these settings. Weight 8 reduced the knee measure further at the cost of larger end-effector error. We keep the original paper comparison at weight 2. The same data informed development.

## Time consistency for arm edits

We test a separate search on the short-leg Soldier walk and run. The candidate set per arm consists of zero and outward rotations of 3, 6, 8, 10 and 12 degrees that improve the capsule objective. We reject wrist shifts above 40 mm and increases in triangle-pair intersections over the unedited frame. We reuse the selected surface masks at weight above 0.5. A per-frame cost combines a penalty of 80 for any intersection, 0.2 per triangle pair, the mean capsule skin depth in millimetres and 0.003 times the squared peak wrist displacement in millimetres. A dynamic program adds either zero or 0.12 times the sum of squared frame-to-frame changes in both correction angles in degrees. The weights are exploratory.

| Motion | RMS correction step before / after temporal penalty | Intersecting frames after | Total pairs before / after penalty |
|---|---:|---:|---:|
| Walk | 0.577 / 0.408 degrees | 25 of 25 | 6,670 / 6,674 |
| Run | 1.000 / 0.707 degrees | 16 of 17 | 2,903 / 2,903 |

A smaller step in the correction angles does not establish smoother perceived motion. The walk still has residual collisions. A protected side admits only zero correction. To test the bypass, supply an optional JSON file such as `{"walk":{"6":["Left","Right"]}}` with one-based frame numbers. This is a format example, not a ground-truth annotation. Keep these results separate with `python scripts/defense/validation.py --protected labels.json --output local-checks`.

## Viewer regression

The browser first restores the original scale and root position. It measures the minimum Y of the skinned geometry excluding hair. The height target is this minimum clamped to zero. Each scaled pose receives a vertical translation to that target. A negative minimum on the original scale also needs correction. Avatar B, Drop Kick frame 51, previously dipped by 24.26 mm even at standard scale.

`node tests/web_clearance.mjs` covers 3 avatars, all 15 clips and 4 presets, including leg scale alone. It checks 15,228 poses, including flips and inversions. It bounds both the difference from the source target and its successive changes at 0.1 mm. This test concerns transforms and skinning. It does not establish perceived smoothness, correct source contact, hair dynamics or identity of every supporting body part. The 15 viewer clips contain no ordinary walk. E1 handles walking separately.

## Reproduction

From the project root, use the locked Windows Python environment in [xx.md](../xx.md). Run `python scripts/defense/validation.py`, then `python tests/defense_regression.py`. The optional manual CI job runs the Blender numerical path without rendering. The visual plates use the local GPU and stay outside the Git repository until incorporated into the slides.

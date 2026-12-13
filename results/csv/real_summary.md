# Real-asset experiment summary (generated)

Source: Xbot.glb - 49k tri, Mixamo rig, 5 real clips. Metrics measured on the deformed skinned mesh.

## E1 main comparison (mean over 5 clips, 24-62 frames each)

| proportion | method | m2 sliding | m3 grounding (m) | m1 penetration (m) |
|---|---|---|---|---|
| standard | L0_naive | 0.2100 | 0.0042 | 0.0111 |
| standard | L1_normalized | 0.2100 | 0.0042 | 0.0111 |
| standard | L4_full | 0.0005 | 0.0000 | 0.0111 |
| chibi | L0_naive | 0.0659 | 0.4157 | 0.0146 |
| chibi | L1_normalized | 0.0659 | 0.0899 | 0.0146 |
| chibi | L4_full | 0.0006 | 0.0000 | 0.0146 |
| longleg | L0_naive | 0.1390 | 0.4306 | 0.0116 |
| longleg | L1_normalized | 0.1390 | 0.0750 | 0.0116 |
| longleg | L4_full | 0.0006 | 0.0000 | 0.0116 |

## E2 cumulative ablation (mean over 5 clips x 3 proportions)

| stage | m2 sliding | m3 grounding (m) | m4 fidelity |
|---|---|---|---|
| L0_naive | 0.1383 | 0.2835 | 0.0000 |
| L1_normalized | 0.1383 | 0.0564 | 0.0000 |
| L2_rootmotion | 0.0431 | 0.0564 | 0.0000 |
| L3_footlock | 0.0006 | 0.0566 | 0.0027 |
| L4_full | 0.0006 | 0.0000 | 0.0027 |

## E3 lock strength (chibi, walk)

| strength | m2 sliding |
|---|---|
| 0 | 0.0633 |
| 0.25 | 0.0476 |
| 0.5 | 0.0317 |
| 0.75 | 0.0159 |
| 1 | 0.0002 |

## E4 stance thresholds (walk / chibi)

| velocity | height | stance L/R | m2 sliding |
|---|---|---|---|
| 0.002 | 0.02 | 3/2 | 0.0000 |
| 0.002 | 0.035 | 5/2 | 0.0000 |
| 0.002 | 0.05 | 5/5 | 0.0000 |
| 0.004 | 0.02 | 3/4 | 0.0000 |
| 0.004 | 0.035 | 5/5 | 0.0000 |
| 0.004 | 0.05 | 6/8 | 0.0001 |
| 0.008 | 0.02 | 8/5 | 0.0002 |
| 0.008 | 0.035 | 10/7 | 0.0002 |
| 0.008 | 0.05 | 12/10 | 0.0004 |
| 0.016 | 0.02 | 12/8 | 0.0003 |
| 0.016 | 0.035 | 14/10 | 0.0003 |
| 0.016 | 0.05 | 16/13 | 0.0671 |

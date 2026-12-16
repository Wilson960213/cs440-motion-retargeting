# Real-asset experiment summary (generated)

Source: Xbot.glb - 49k tri, Mixamo rig, 5 real clips. Joint tracks, an arm capsule test and deformed foot vertices.

## E1 main comparison (17-62 frames per clip, m2 uses 5/4/4 valid clips)

| proportion | method | m2 sliding | m3 grounding (m) | m1 penetration (m) |
|---|---|---|---|---|
| standard | L0_naive | 0.2100 | 0.0042 | 0.0111 |
| standard | L1_normalized | 0.2100 | 0.0042 | 0.0111 |
| standard | L4_full | 0.0005 | 0.0000 | 0.0111 |
| chibi | L0_naive | 0.0835 | 0.4379 | 0.0558 |
| chibi | L1_normalized | 0.0835 | 0.0678 | 0.0558 |
| chibi | L4_full | 0.0008 | 0.0000 | 0.0558 |
| longleg | L0_naive | 0.1706 | 0.4703 | 0.0257 |
| longleg | L1_normalized | 0.1706 | 0.0354 | 0.0257 |
| longleg | L4_full | 0.0007 | 0.0000 | 0.0257 |

## E2 cumulative ablation (mean over 5 clips x 3 proportions; m2 over 13 defined cells per stage)

| stage | m2 sliding | m3 grounding (m) | m4 fidelity |
|---|---|---|---|
| L0_naive | 0.1589 | 0.3041 | 0.0000 |
| L1_normalized | 0.1589 | 0.0358 | 0.0000 |
| L2_rootmotion | 0.0497 | 0.0358 | 0.0000 |
| L3_footlock | 0.0007 | 0.0360 | 0.0028 |
| L4_full | 0.0007 | 0.0000 | 0.0028 |

## E3 lock strength (chibi, walk)

| strength | m2 sliding |
|---|---|
| 0 | 0.0642 |
| 0.25 | 0.0483 |
| 0.5 | 0.0322 |
| 0.75 | 0.0161 |
| 1 | 0.0002 |

## E4 stance thresholds (walk / chibi)

| velocity | height | stance L/R | m2 sliding |
|---|---|---|---|
| 0.002 | 0.02 | 3/2 | 0.0000 |
| 0.002 | 0.035 | 5/2 | 0.0000 |
| 0.002 | 0.05 | 5/5 | 0.0000 |
| 0.004 | 0.02 | 3/4 | 0.0000 |
| 0.004 | 0.035 | 5/5 | 0.0001 |
| 0.004 | 0.05 | 6/8 | 0.0001 |
| 0.008 | 0.02 | 8/5 | 0.0002 |
| 0.008 | 0.035 | 10/7 | 0.0002 |
| 0.008 | 0.05 | 12/10 | 0.0004 |
| 0.016 | 0.02 | 12/8 | 0.0003 |
| 0.016 | 0.035 | 14/10 | 0.0003 |
| 0.016 | 0.05 | 16/13 | 0.0679 |

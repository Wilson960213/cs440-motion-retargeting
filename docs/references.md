# Related work & reference library

Reference library for **Motion Retargeting to Anime-Proportioned Characters**
(CS440 final project, Group 23). Links / DOIs were checked against the ACM DL,
arXiv and publisher pages on 2026-12-16.

Tags: `[cited]` = already in the report / proposal reference list;
`[candidate]` = verified, useful for Related Work or Q&A; `[tool]` = asset/format/tool.

## 0. Gap map — how this project sits in the literature

| Thread | Representative work | What exists | What this project adds |
|---|---|---|---|
| Constrained retargeting | Gleicher 1998; Popović & Witkin 1999 | rotation-preserving retargeting; spacetime constraints | an explicit 4-stage pipeline + a measurable protocol for stylized proportions |
| Foot-skate cleanup | Kovar et al. 2002; Ikemoto et al. 2006; Mourot et al. 2022 | contact detection + IK foot-skate fixes | stance-based two-bone lock + grounding, measured on the deformed skin (m2/m3) |
| Geometry-aware retargeting | SAME 2023; MeshRet 2024; adaptive anchors 2026 | learned / geometry-aware retargeting that avoids interpenetration | honest negative result: our stages do not touch arm-into-torso penetration (m1) |
| Anime-specific | UniRig 2025; Anime-Ready 2026 | auto-rigging; anime body models (Anime-SMPL) | retargeting + metrics on anime-proportioned rigs; VRoid showcase |
| IK foundations | CCD (Wang & Chen 1991); FABRIK 2011; IK survey 2018 | solvers and taxonomy | iterative two-bone CCD with a world→local pose-channel write-back |

## 1. Classical motion retargeting

**[cited] Gleicher 1998** — M. Gleicher. *Retargetting motion to new characters.*
SIGGRAPH 1998, pp. 33–42. https://doi.org/10.1145/280814.280820
The original constrained-retargeting formulation (spacetime constraints on motion
features); our framing follows it. (Official title spelling: "Retargetting".)

**[cited] Popović & Witkin 1999** — Z. Popović, A. Witkin. *Physically based motion
transformation.* SIGGRAPH 99, pp. 11–20. https://doi.org/10.1145/311535.311536
Scaling + IK for physically based motion transformation; the second half of the
classical lineage.

**[candidate] Yamane, Ariki & Hodgins 2010** — K. Yamane, Y. Ariki, J. K. Hodgins.
*Animating non-humanoid characters with human motion data.* SCA 2010, pp. 169–178.
https://doi.org/10.2312/SCA/SCA10/169-178
Closest classical precedent for targets with "significantly different" proportions
or topology: shared-GPLVM pose mapping + dynamics optimisation; good citation for
"proportions break retargeting".

**[candidate] SAME 2023** — S. Lee, T. Kang, J. Park, J. Lee, J. Won.
*SAME: Skeleton-agnostic motion embedding for character animation.* SIGGRAPH Asia
2023. https://doi.org/10.1145/3610548.3618206 · code: https://github.com/sunny-Codes/SAME
Disentangles skeleton from motion in a learned embedding; skeleton-agnostic
animation tasks. Contrast: our pipeline is training-free / analytic.

**[candidate] Villegas et al. 2018** — R. Villegas, J. Yang, D. Ceylan, H. Lee.
*Neural kinematic networks for unsupervised motion retargetting.* CVPR 2018,
pp. 8639–8648. arXiv:1804.05653
RNN + forward-kinematics layer, unsupervised retargeting across bone lengths
(Mixamo). The learned alternative to the analytic pipeline.

**[candidate] Aberman et al. 2019** — K. Aberman, R. Wu, D. Lischinski, B. Chen,
D. Cohen-Or. *Learning character-agnostic motion for motion retargeting in 2D.*
SIGGRAPH 2019 / ACM TOG 38(4), Art. 75. https://doi.org/10.1145/3306346.3322999
"Motion vs skeleton" decomposition in 2D; useful for the representation argument.

## 2. Foot-skate, stance detection, grounding

**[candidate] Kovar, Schreiner & Gleicher 2002** — L. Kovar, J. Schreiner,
M. Gleicher. *Footskate cleanup for motion capture editing.* SCA 2002, pp. 97–104.
https://doi.org/10.1145/545261.545277
Canonical foot-skate cleanup (contact detection + IK). Strongest missing citation
for "foot locking is a standard correction".

**[candidate] Ikemoto, Arikan & Forsyth 2006** — L. Ikemoto, O. Arikan,
D. Forsyth. *Knowing when to put your foot down.* I3D 2006, pp. 49–53.
https://doi.org/10.1145/1111411.1111420
Foot-plant detection from velocity / height cues, then IK; directly comparable to
our stance thresholds and the E4 sweep.

**[candidate] UnderPressure 2022** — L. Mourot, L. Hoyet, F. Le Clerc, P. Hellier.
*UnderPressure: Deep learning for foot contact detection, ground reaction force
estimation and footskate cleanup.* Computer Graphics Forum 41(8), 2022.
https://doi.org/10.1111/cgf.14635 · arXiv:2208.04598
Learned contact detection outperforms height/velocity heuristics — our heuristic is
the classic baseline; cite in the threshold / limitations discussion.

**[candidate] PadFoot 2026** — J. Lee and J. Won. *PadFoot: Synthesizing detailed foot motion from
body motion capture.* [SIGGRAPH Asia 2026 Conference Papers](https://jiyewise.github.io/projects/PadFoot/). https://doi.org/10.1145/3829340.3842178
Kinematic optimisation for foot motion detail beyond contact; future-work direction.

## 3. Geometry-aware / skinned-mesh retargeting

**[candidate] MeshRet 2024** — Z. Ye, J.-W. Liu, J. Jia, S. Sun, M. Z. Shou.
*Skinned motion retargeting with dense geometric interaction perception.*
NeurIPS 2024 (Spotlight). arXiv:2410.20986 · code: https://github.com/abcyzj/MeshRet
Dense mesh interaction field: prevents self-interpenetration and preserves contact.
Directly relevant to our m1 (penetration) limitation and future work.

**[candidate] Spatially adaptive interaction guidance 2026** — S. Choi, S. Hong,
C. Kim, J. Nam, J. Jeon, J. Noh. *Skinned motion retargeting with spatially adaptive
interaction guidance.* arXiv:2605.19355 (2026).
Geometry-aware retargeting that repositions anchors for exaggerated target
proportions — newest work in the thread our m1 points to.

## 4. IK foundations

**[candidate] Wang & Chen 1991 (CCD)** — L.-C. T. Wang, C. C. Chen. *A combined
optimization method for solving the inverse kinematics problem of mechanical
manipulators.* IEEE Trans. Robotics and Automation 7(4):479–491, 1991.
The cyclic-coordinate-descent family our two-bone solver belongs to.

**[candidate] FABRIK 2011** — A. Aristidou, J. Lasenby. *FABRIK: A fast, iterative
solver for the inverse kinematics problem.* Graphical Models 73(5):243–260, 2011.
https://doi.org/10.1016/j.gmod.2011.05.003
Classic position-based iterative IK alternative.

**[candidate] IK survey 2018** — A. Aristidou, J. Lasenby, Y. Chrysanthou,
A. Shamir. *Inverse kinematics techniques in computer graphics: A survey.*
Computer Graphics Forum 37(6):35–58, 2018. https://doi.org/10.1111/cgf.13310
Taxonomy (analytic / numerical / data-driven / hybrid) to place our iterative
two-bone CCD.

## 5. Learning-based and recent (2024–2026)

**[candidate] GMR / Retargeting Matters 2025** — J. P. Araujo, Y. Ze, P. Xu, et al.
*Retargeting matters: General motion retargeting for humanoid motion tracking.*
arXiv:2510.02252 (2025). Code: https://github.com/YanjieZe/GMR
Modern general retargeter for humanoid tracking; compares PHC and ProtoMotions.

**[candidate] SCAIL 2025** — W. Yan et al. *SCAIL: Towards studio-grade character
animation via in-context learning of 3D-consistent pose representations.*
arXiv:2512.05905 (2025, rev. 2026).
Video-driven stylized character animation — the generative-video neighbour of our
kinematic pipeline.

**[candidate] XRetarget 2026** — Y. Du et al. *XRetarget: Cross-robot humanoid
motion retargeting via transfer of link orientations and foot-contact timing.*
arXiv:2612.23821 (2026).
Transfers link orientations and foot-contact timing; recent and foot-contact
focused.

**[cited] UniRig 2025** — J.-P. Zhang, C.-F. Pu, M.-H. Guo, Y.-P. Cao, S.-M. Hu.
*One model to rig them all: Diverse skeleton rigging with UniRig.* SIGGRAPH 2025 /
ACM TOG 44(4). arXiv:2504.12451 · code: https://github.com/VAST-AI-Research/UniRig
Automatic rigging (anime characters among its categories); motivates our
skeleton-mapping stage and topology tolerance.

**[candidate] Anime-Ready 2026** — *Anime-Ready: Controllable 3D anime character
generation with body-aligned component-wise garment modeling.* ICLR 2026.
Introduces Anime-SMPL (a stylized anime-proportion body model) — evidence that anime
proportions need dedicated body models; useful context for "anime-proportioned".

## 6. Assets, formats, tools `[tool]`

| Item | Link | Used for |
|---|---|---|
| Mixamo | https://www.mixamo.com | source motion library (Xbot/Soldier clips; 18 anime GLB clips) |
| three.js example models (Xbot.glb, Soldier.glb) | https://github.com/mrdoob/three.js/tree/dev/examples/models/gltf | real rigged GLB assets (r160, MIT) |
| VRoid Studio | https://vroid.com/en/studio | anime avatars AvatarSample_A/B/C |
| VRM / VRM Animation spec | https://vrm.dev/ | VRM 0.x humanoid; VRMA |
| @pixiv/three-vrm | https://github.com/pixiv/three-vrm | web viewer (MToon, spring bones) |
| Blender Python API (bpy) | https://docs.blender.org/api/current/ | headless pipeline + renders |
| MeshRet code | https://github.com/abcyzj/MeshRet | reference implementation |
| SAME code | https://github.com/sunny-Codes/SAME | reference implementation |
| GMR code | https://github.com/YanjieZe/GMR | reference implementation |
| UniRig code | https://github.com/VAST-AI-Research/UniRig | reference implementation |
| vrm-mixamo-retarget | npm package `vrm-mixamo-retarget` | Mixamo→VRM retarget utility (browser-side; cf. §1c path) |
| AI4Animation | https://github.com/sebastianstarke/AI4Animation | neural character animation reference |

## 6b. Industry context — miHoYo / HoYoverse AI (press & demos, not peer-reviewed)

Earlier CS440 topic research (2026-11-26) looked at miHoYo's AI line. One-line
summary: miHoYo does **not** publish an "AI modelling foundation model"; its AI
work is about **making characters come alive** — performance, interaction,
production efficiency. Use these in the talk as industry motivation only, not as
technical citations.

| Item | Who | What it is | Relevance |
|---|---|---|---|
| **逆熵 AI 工作室 / 数字人鹿鸣 (Lumi)** | miHoYo (逆熵 founded 2018–2020) | 大模型 Glossa + 3D 数字人鹿鸣: 模型生成、动作捕捉、基于 AI 的半自动服装解算、AI 配音; UE real-time render | The closest thing to "miHoYo AI modelling": a production pipeline, not an open model. No paper, closed. |
| **LPM 1.0 (Large Performance Model)** | **Anuttacon** (蔡浩宇's own company, founded 2024 — not miHoYo) | 17B Diffusion Transformer for single-person full-duplex audio-visual character performance; identity-consistent, real-time streaming; arXiv:2604.07823 (Apr 2026); https://large-performance-model.github.io/ | Video generation, **not** 3D modelling; strongest "character performance" demo in the industry. |
| **《崩坏：星穹铁道》 AI in production** | miHoYo (producer 蒋大卫, 2023) | AI tools used for 角色行为管理、**3D 建模调优**、NPC 台词; aiming at "对话永不重复的智能 NPC" | The only public mention of AI in miHoYo's 3D modelling loop — no details, no numbers. |
| **EchoX internal agent platform / AI 三视图** | miHoYo (云栖大会 2026 report) | internal agent platform (code agents + tooling); auto-extract object 三视图 + colour variants from scene 原画 | production-efficiency context for art pipelines. |
| **Toon shading (原神)** | miHoYo | Ramp shading + SDF face shadow + MatCap + fake SSS, per-character hand-tuned (from the Nov-26 NPR/toon survey) | industry evidence that anime-style rendering is hand-tuned craft. |

Sources (press): wallstreetcn.com/articles/3688218; 36kr m.36kr.com/p/3440820674861193;
dfcfw PDF `游戏新势力系列——从米哈游学到了什么？`; wallstreetcn.com/articles/3687714;
hub.baai.ac.cn/view/58298; arXiv:2604.07823.

**Takeaway for this project**: miHoYo's "AI modelling" is a closed, hand-tuned
production line (逆熵/鹿鸣) plus an adjacent video-performance model (LPM 1.0,
Anuttacon). What this project offers that they do not publish is the opposite:
an open, reproducible, *measured* retargeting pipeline for anime-proportioned
rigs (4 metrics on the deformed mesh, 142 runs over 94 configurations, honest caveats) + a VRoid showcase (not part of E1–E8).

## 6c. Industry labs — other vendors (papers / technical reports; weights mostly closed)

Same question as 6b, asked of other companies: which industry projects have a
**paper you can read** even if the model is closed? Grouped by distance to this
project. All arXiv IDs verified 2026-12-16.

### 3D character / asset generation ("建模")

| Org | Project | Paper | Why it matters here |
|---|---|---|---|
| Tencent Hunyuan | **Hunyuan3D 2.0 → 2.5 → Studio** | arXiv:2501.12202 (2.0), arXiv:2506.16504 (2.5, 10B LATTICE shape model), arXiv:2509.12815 (Studio: end-to-end game-ready pipeline) | open-source shape+texture; Studio explicitly aims at *game-ready* assets; the generation half of the pipeline we sit in the middle of |
| ByteDance Seed | **Seed3D 1.0 / 2.0** | arXiv:2510.19944, arXiv:2605.13862 | *simulation-ready*: outputs URDF joints for Isaac Sim — generation is now judged by whether the asset can be animated/simulated |
| ByteDance Intelligent Creation | **DreamCharacter-1** | arXiv:2607.07817 (2026-07) | product-ready character generation: geometry preference RL + texture post-training + **native animation compatibility** + inference speed |
| VAST / Tripo + Tsinghua | **UniRig** | arXiv:2504.12451, SIGGRAPH 2025 | auto-rigging (already `[cited]`) — skeleton prediction the generation side needs |
| Deemos / Meshy / Tripo (products) | Rodin, Meshy, Tripo | commercial, no peer-reviewed report | the "AI 3D 建模" commercial tier; closed |

### Character animation / motion ("表演与动作")

| Org | Project | Paper | Why it matters here |
|---|---|---|---|
| Kuaishou Kling | **Kling-MotionControl** | arXiv:2603.03160 (2026-03) | DiT framework for *holistic character animation*: motion dynamics from a driving video onto a reference image; evaluates fidelity, open-domain generalization, visual quality — human preference, not a kinematic metric |
| Kuaishou Kling | Kling-Omni | arXiv:2512.16776 | generalist multimodal video-to-video reference |
| ByteDance | **OmniHuman-1 / OmniHuman-1.5** | arXiv:2502.01061, arXiv:2508.19209 | single-image human animation from audio+pose; "any aspect ratio and **body proportion**" (portrait/half/full); 1.5 adds cognitive-simulation dialogue |
| Alibaba Wan | **Wan-Animate / Wan-Animate-2** | arXiv:2509.14055, arXiv:2608.06009 | character animation + replacement using spatially-aligned **skeleton signals** (closest industrial analogue to skeleton-driven retargeting) |
| NVIDIA | **Audio2Face-3D** | arXiv:2508.16401 (open-sourced 2025) | audio→facial animation; the paper documents **data, architecture, retargeting methodology, metrics, use cases** — a template for how to report retargeting work |
| Meta | **Meta Motivo** | arXiv:2504.11054 (ICLR 2025) | whole-body humanoid *behavioral foundation model* (SMPL, AMASS, MuJoCo); the "motion foundation model" direction |
| Ubisoft La Forge | **Learned Motion Matching** | SIGGRAPH 2020 (Holden & Kanoun) | production animation: motion matching + **IK to remove foot sliding** — industry confirmation that foot-lock/IK cleanup is standard practice |
| NetEase Fuxi AI Lab | stylized-character facial animation, avatar crafting | arXiv:2503.01158; VR 2023 "Fully Automatic Blendshape Generation for Stylized Characters" | their "stylized character" line is face/blendshape, not body retargeting — adjacent, not overlapping |
| **半图科技 SemiGraph** (founded 2024, ex-miHoYo 逆熵 AI head 邢骏) | "人类行为模型"; video→3D animation product | press only (36kr / 21jingji / QQ 2026) | claims it handles **脚滑 / 穿模 / 重心不稳** — the exact three artifacts our m1/m2/m3 measure; industry evidence for the problem statement |

### What is worth borrowing (for this project's talk / future work)

1. **Kling-MotionControl** — their framing ("motion dynamics from driving video →
   reference character") and evaluation axes (fidelity / generalization / visual
   quality / human preference). Our 4-metric protocol is the missing quantitative
   side they do not publish.
2. **OmniHuman-1** — explicitly targets "any body proportion". Same pain as
   "anime-proportioned characters", different fix (data scale, 18.7k h). Good
   contrast slide: scale vs. analytic geometry correction.
3. **NVIDIA Audio2Face-3D** — a company paper that actually documents its
   *retargeting methodology and metrics*. Use its evaluation structure as a model
   for how to present ours.
4. **Ubisoft Learned Motion Matching** — foot sliding is removed by IK at the end
   of a production animation pipeline → our L3/L4 stage is the standard trick, not
   an ad-hoc hack.
5. **Seed3D / DreamCharacter-1 / Hunyuan3D Studio** — "simulation-ready",
   "native animation compatibility", "game-ready" are now acceptance criteria for
   3D generation; retargeting is the downstream half of that chain, which is
   exactly what we measure.
6. **半图科技** — independent industry statement that foot sliding, penetration
   and balance are *the* open artifacts in 3D anime animation (our m1/m2/m3).

## 7. Related Work additions — incorporated in the report (2026-12-16)

Now cited in `docs/cs440_final_report.html` (refs [6]–[11] in the updated eight-page report):

1. **Kovar 2002** [6] — anchor the foot-lock / foot-skate-cleanup family.
2. **Ikemoto 2006** [7] — stance detection from velocity/height thresholds.
3. **SAME 2023** [10] — learned skeleton-agnostic retargeting (contrast with ours).
4. **MeshRet 2024** [11] — geometry-aware retargeting; anchors the m1 limitation.
5. **Yamane 2010** [9] — non-humanoid / different-proportion motion transfer.

Also added in the same edit: UnderPressure 2022 [8] (learned contact detection),
and the industry contrast sentence cites Kling-MotionControl [12] and
OmniHuman-1 [13]. Optional context not yet cited: UniRig 2025 [3, already cited] +
Anime-Ready 2026 for the anime-proportion angle.

**Formal citation forms for the §6c borrow list** (if needed in a later draft):
- NVIDIA — C. Chung et al. *Audio2Face-3D: Audio-driven realistic facial animation
  for digital avatars.* arXiv:2508.16401 (2025).
- Kling Team. *Kling-MotionControl technical report.* arXiv:2603.03160 (2026).
- G. Lin et al. *OmniHuman-1: Rethinking the scaling-up of one-stage conditioned
  human animation models.* arXiv:2502.01061 (2025).
- D. Holden, O. Kanoun. *Learned motion matching.* SIGGRAPH 2020.
- ByteDance Seed. *Seed3D 2.0.* arXiv:2605.13862 (2026); *DreamCharacter-1*
  arXiv:2607.07817 (2026); Tencent Hunyuan. *Hunyuan3D Studio* arXiv:2509.12815.

## 8. Citation notes (verified)

- Gleicher DOI is **10.1145/280814.280820** (not …818 — that is a different paper).
- Popović & Witkin DOI is **10.1145/311535.311536** (not …547).
- IK survey DOI is **10.1111/cgf.13310**.
- Page numbers above follow the ACM DL / publisher pages; arXiv IDs as linked.

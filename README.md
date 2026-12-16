# Motion Retargeting to Anime-Proportioned Characters — Project Framework

## December 18 defense

Use [CS440_Defense.pptx](docs/CS440_Defense.pptx) on this branch. The [slide PDF](docs/CS440_Slides.pdf) is a projection backup. The older E1–E4 file is historical. [Review status](docs/closeout.md) links each correction to its evidence and lists the checks that still need people or new data.

Follow the [9 min 10 s presenter guide](docs/defense_guide.md). The [rehearsal checklist](docs/rehearsal_checklist.md) covers packing, timing, projection checks and the 12/20 submission. On slide 10 play [contact.mp4](results/defense/contact.mp4) separately for 20 seconds. The [shoe close-up](results/defense/comparison.jpg) and [six walking cases](results/defense/findings.png) are backups.

For questions, download [CS440_Lab.html](results/defense/extension/CS440_Lab.html) and [showcase.mp4](results/defense/extension/showcase.mp4) to the same directory. Open the HTML offline and step between frames 5 and 6 of short-leg Soldier. The one-minute film shows the soles, knees, contact windows and arm clearance. The [report](docs/cs440_final_report.pdf) gives the full comparisons in Tables 4–7 on pages 6–7.

Independent pre-defense review (commit 08f4767): [review/CS440_Review.md](review/CS440_Review.md), [review/CS440_Window_Check.html](review/CS440_Window_Check.html) and [review/CS440_Review_Evidence.zip](review/CS440_Review_Evidence.zip).
Asset sources, embedded metadata and local replacement notes: [docs/asset_provenance.md](docs/asset_provenance.md).

![Short-leg Soldier, frame six. Left knee flexion is 31.1 degrees at hard release and 56.2 degrees with temporal fitting.](results/defense/extension/knee.jpg)

### What the walking results show

| Comparison | Finding | Limitation |
|---|---|---|
| [E5 · fixed ankle vs rolling anchor](results/defense/surface.csv) | Mean sole drift fell from 7.87 to 1.21 mm per pair, down 84.6% across six equally weighted walking cases. | 80 target-detected support pairs. Ankle motion increased. Only five running pairs qualified. |
| [E6 · hard release vs temporal fit](results/defense/extension/release.csv) | Knee flexion second-difference RMS fell from 7.69 to 6.83 °/frame². | Pose error rose from 0.319% to 0.435% of height. Standard Soldier had slightly higher knee RMS and drift. |
| [E7 · change only the scoring windows](results/defense/extension/rescore.csv) | At 20 mm, the same fixed and rolling poses yielded 24.41 and 23.01 mm per pair, a 5.8% drop. | 55 standard-rig pairs reused across three proportions. Neither timing rule has independent contact labels. |
| [E8 · separate arm experiment](results/defense/extension/arms.csv) | Mean skin depth inside a torso capsule fell from 3.34 to 1.26 mm across 12 cases. Maximum hand shift was 39.83 mm. | A capsule approximates the torso. It cannot establish a collision-free mesh or identify intentional contact. |

[xx.md](xx.md) records methods, commands, checks and remaining tasks. Run `python scripts/defense/package.py CS440_Defense_1217.zip` in the defense environment for a portable copy. The [E5 pair data](results/defense/pairs.csv) and [five-level sweep](docs/xx-contact.md) support further inspection. The original 142 Xbot rows reproduce at 24 fps. The older 30 fps demo only corrects root height. Run `python scripts/serve_web.py` for the separate VRoid viewer.

[Additional checks](docs/validation.md) cover timing, source height, parameter sensitivity and bounded arm movement. Rescoring L4 on the 22 standard Xbot walk pairs yields 0.04, 19.35 and 32.45 mm per pair on standard, short and long legs. Only two pairs qualify on all three. In E9, the optional source-height transfer retains 94.4% and 94.6% of the source mean on the 8 Xbot and 6 Soldier run frames above 5 mm. These ratios measure transfer fidelity. We have no independent contact labels.

The 20-second comparison and 60-second walkthrough use Blender pose data and offline compositing. The live browser viewer uses separate exported animation tracks. The short below uses Cycles renders.

Portfolio short ([portfolio_demo.mp4](results/portfolio/portfolio_demo.mp4), 19.8 s, 1920×1080, 30 fps): built by `scripts/portfolio/cinematic.py` (Blender 5.1.2 Cycles OptiX on the RTX 5070, 32 spp, lit Principled materials, cyan/magenta rim lights, DOF, tracking camera) and `scripts/portfolio/compose.py` (title cards, projected joint trails and foot-height contact rings from the same scene's bone tracks). It reuses the existing VRoid showcase scene: Cartwheel on AvatarSample_A, Salsa Dancing on AvatarSample_B, and a synchronized standard-vs-chibi Cartwheel (`--dual`: the chibi twin is duplicated from AvatarSample_A, scaled through pose-bone scale with legs ×0.5 and head ×1.9, and grounded per frame from its body skin). The closing mesh-check chapters come from `scripts/portfolio/collision_still.py`, which replays the guarded E8 arm adjustment and highlights intersecting forearm/hand and torso triangles with the same weight > 0.5 disjoint-triangle BVH test as `review/evidence/audit_surface.py`: an 8-frame short-leg Soldier walk sequence (arm faces per frame e.g. 309→145 down to 192→67; residual intersections remain in all 25 frames) plus the clean example short-leg Soldier run frame 5 (33→0 arm faces, 54→0 triangle pairs; [collision_clean_case.png](results/portfolio/collision_clean_case.png)) and frame 6 ([collision_highlight.png](results/portfolio/collision_highlight.png)); `collision_plate.py` builds the still plates. Posters: [poster_cartwheel.png](results/portfolio/poster_cartwheel.png), [poster_salsa.png](results/portfolio/poster_salsa.png), [poster_dual.png](results/portfolio/poster_dual.png). It is presentation only, not an E1-E8 result; asset terms remain those in [docs/asset_provenance.md](docs/asset_provenance.md). The offline ZIP now carries the short, posters and both collision plates.

## Original framework and baseline


CS440 Final Project, Group 23 (Wang Ruifan 1230027498 / Luo Weicheng 1230024266).
The proposal, controlled Xbot study, contact extension and VRoid showcase have different scopes. See xx.md for the differences.

The original workstation paths below are historical. The current isolated environment and replay instructions are in xx.md.

**Original E1–E4 deliverables** (Dec 2026): `docs/cs440_final_slides.pptx` (12 slides,
speaker notes on every slide), `docs/cs440_final_report.pdf` (now 8 A4 pages with E5–E9, HTML
source in `docs/cs440_final_report.html`), `docs/build_slides.py` regenerates the
deck (reads the CSVs / metrics.json / GLBs directly; needs `python-pptx` and
`Pillow`, both in `requirements.txt`), `docs/build_report.py` regenerates the PDF
(headless Chrome). Demo videos: `results/blender_real/xbot/real_demo.mp4`,
`results/blender_real/soldier/real_demo.mp4` and
`results/blender_anime/anime_demo.mp4`.

Course requirements (grading weights, deadlines, presentation slot) and the
requirement-to-deliverable map: `docs/course_requirements.md`. The submitted
checkpoint-1 proposal is in `docs/cs440_project_proposal.pdf` (source: `.md`).
Related work and the reference library (papers, code, tools, gap map):
`docs/references.md`.

---

## 1. Proposal → module map

| Proposal section | Framework module | Status |
|---|---|---|
| 3.1 Skeleton mapping (joint correspondence, tolerate topology diffs) | `src/retarget/pipeline.py::load_joint_map`, `config/joint_map.json` | implemented |
| 3.2 Bone-length normalization (keep rotation, rescale length) | `src/retarget/pipeline.py::normalize_bones`, `src/skeleton.py::Skeleton.scaled` | implemented |
| 3.3 Foot locking with two-bone IK | `src/retarget/pipeline.py::lock_feet_in_stance`, `src/skeleton.py::two_bone_ik` | implemented |
| 3.4 Grounding correction | `src/retarget/pipeline.py::grounding_correction` | implemented |
| 3.5 Stance detection (velocity + height thresholds) | `src/io/synthetic.py::detect_stance_from_motion` | implemented |
| 3.6 Blender Python implementation (bpy, BVH/FBX, IK constraints, offscreen render) | `src/io/bpy_loader.py`, `scripts/run_retarget.py` | implemented |
| 4 m1 Penetration (capsule/mesh, not bbox) | `src/metrics/evaluate.py::penetration` | implemented |
| 4 m2 Foot sliding (stance ankle displacement) | `src/metrics/evaluate.py::foot_sliding` | implemented |
| 4 m3 Grounding error | `src/metrics/evaluate.py::grounding_error` | implemented |
| 4 m4 Motion fidelity (rotation + trajectory) | `src/metrics/evaluate.py::motion_fidelity` | implemented |
| 4 E1 main comparison (5 motions x 3 proportions x 3 methods) | `experiments/run_experiments.py::run_e1` | implemented |
| 4 E2 ablation (cumulative stages) | `experiments/run_experiments.py::run_e2` | implemented |
| 4 E3 exploratory probe (fixed foot-lock strength per run) | `experiments/run_experiments.py::run_e3` | implemented |
| 4 E4 sensitivity (stance threshold sweep) | `experiments/run_experiments.py::run_e4` | implemented |
| 4 Output (per-cell bars, ablation curves, comparison demo) | `experiments/make_figures.py`, `experiments/make_real_figures.py`, `results/` | implemented |
| 6 go/no-go fallback (procedural stylized rigs) | `src/io/synthetic.py` | implemented |

### 1b. Real-asset path (rigged GLB, deformed-mesh metrics)

The same proposal sections, re-implemented against a real imported rig instead of
the synthetic skeleton, combining joint tracks, arm capsule overlap and deformed vertices:

| Proposal section | Real-asset module |
|---|---|
| 3.2 proportions via pose-bone scale (axis-aware, chain-compensated) | `src/io/real_asset.py::apply_bone_scale` |
| 3.3 foot locking, two-bone CCD on the pose | `src/retarget/real_pipeline.py::apply_foot_lock` |
| 3.4 per-frame root grounding from the skin | `src/retarget/real_pipeline.py::run_cell` (L4) |
| 3.5 stance detection | `src/retarget/real_pipeline.py::detect_stance` |
| 4 m1–m4 on deformed vertices | `src/metrics/real_evaluate.py` |
| 4 E1–E4 | `experiments/run_real_experiments.py` |
| 4 Output figures + summary table | `experiments/make_real_figures.py` |
| threshold calibration evidence | `scripts/probe_stance.py`, `scripts/probe_ik.py`, `scripts/probe_footlock.py` |

Two rig/motion paths are supported, exactly as the proposal requires:
* **Real-asset path** — Mixamo-standard rigged GLB (`Xbot.glb`) with five baked
  clips, imported through `bpy`, retargeted and measured with joint and mesh data.
  This is now the path that E1–E4 run on.
* **Fallback path (`--mode synthetic`)** — procedurally generated rigs with varied
  head-body ratios, used if real assets are unavailable (proposal section 6
  go/no-go fallback). Kept as the smoke-test path.

### 1c. Anime-avatar showcase (VRoid VRM 0.x + Mixamo animation-only GLB clips)

`results/blender_anime/anime_demo.mp4` is the visual showcase: 11 Mixamo clips
driven on three VRoid Studio sample avatars (AvatarSample_A/B/C, textured MToon
materials) in a bright studio, 1280x720 @ 30 fps, ~35 s.

| Stage | Module |
|---|---|
| read animation-only Mixamo GLB (no skin: 66 nodes, 22 mapped bones) | `src/io/mixamo_glb.py::MixamoClip` |
| per-bone world-space rotation deltas (glTF Y-up -> Blender Z-up, 180° yaw) | `MixamoClip.frames` |
| import VRoid `.vrm` (via a `.glb` copy), collect skinned meshes | `src/io/anime_rig.py::import_vroid` |
| pose transfer onto `J_Bip_*` bones via local bases computed from world deltas | `src/io/anime_rig.py::AnimeRig.apply` |
| hips travel scaled by leg-length ratio `leg_vrm / leg_clip` | `MixamoClip.leg_len`, `leg_length()` |
| contact-aware grounding: `-foot_min_z` on contact frames, interpolated across airborne gaps | `src/io/anime_rig.py::contact_offsets` |
| 1280x720 frames, per-clip framing from mesh bounds, animatable blob shadow | `scripts/build_anime_demo.py` |
| title cards / labels / progress bar -> mp4 + contact sheet | `scripts/compose_anime_demo.py` |

Run (single process — concurrent EEVEE instances fight over one GPU and get
~9x slower in total):
```
.venv\Scripts\python.exe scripts\build_anime_demo.py      # 881 frames, ~1.5 s/frame
.venv\Scripts\python.exe scripts\compose_anime_demo.py    # anime_demo.mp4 + anime_contact_sheet.png
```
Env: `ONLY=Backflip,Salute` renders a subset; `PREVIEW=1` renders 3 stills per clip.

Asset notes (check before adding clips):
* `assets/motions/mixamo_glb/` holds 18 curated animation-only GLBs from the
  `deevid-mixamo-assets` collection (66 nodes, no mesh/skin — Blender's glTF
  importer would only make loose Empties, hence the custom reader).
* Upstream `Jumping_Jacks.glb` has broken FK (feet float 1.5 m, body ends lying
  on the floor) and `Robot_Hip_Hop_Dance.glb` is byte-identical to `Boxing.glb`;
  both were removed. `Roundhouse_Kick.glb` starts lying on the ground, dropped too.
* VRoid VRM 0.x faces -Z in glTF (+Y in Blender), Mixamo faces +Z (-Y in
  Blender), hence the 180° yaw conjugation in `MixamoClip`. Both rigs rest in a
  T-pose, so world deltas transfer without per-bone roll fixups.
* VRM materials import as MToon-converted emission/transparent nodes, so the
  avatars are effectively unlit; floor is lit, backdrop is an emission gradient.

### 1d. Real-time playback: interactive Blender scene + browser viewer

The film above is rendered offline, but the same retargeted motion can be
scrubbed / orbited in real time in two ways.

**A. Blender scene** — `results/blender_anime/anime_showcase.blend` (21 MB, 881-frame timeline at 30 fps)
* Built by `scripts/build_anime_blend.py` from the same pipeline as the film:
  one baked Action per avatar armature (22 bone quats + hips location + root
  location per frame), per-clip visibility via `hide_viewport` / `hide_render`
  keyed with constant interpolation, per-clip camera cuts, and per-frame blob
  shadow (location / scale / `BLOB_A` alpha).
* Launch: double-click `open_anime_demo.bat` → bundled Blender GUI opens in
  camera view with material preview, overlays off, playback loops automatically
  (`scripts/anime_view.py`). Space = play/pause, drag timeline to scrub, numpad 0
  toggles camera view. Opening the `.blend` directly also works (press Space).
* Implementation traps (cost real debugging time):
  * *two-phase build*: once an armature owns an Action, `view_layer.update()`
    evaluates that Action and corrupts any manual pose measurement → measure all
    clips first (no actions), write keyframes second.
  * *hips pose-bone location must be keyed too*: keying only bone rotations and
    object location drops the clip's pelvis bob/jump displacement (~9 cm off on
    Salute, ground contact lost).
  * *GENERATED blob texture* does not survive `.blend` reload → write it to
    `results/blender_anime/_blob_tex.png`, load + `pack()`, re-link the node.
  * *Blender 5.x layered Actions* have no `Action.fcurves`; iterate
    `action.layers[*].strips[*].channelbags[*].fcurves` instead.

**B. Browser (WebGL) viewer** — `assets/web/` (self-contained, served over localhost)
* `start_web_demo.bat` starts a loopback-only static server on `http://127.0.0.1:8137/`
  and opens the page. (`file://` will not work: ES modules + fetch need HTTP.)
* Stack: three.js 0.170 (local copy in `assets/web/vendor/`) + `@pixiv/three-vrm`
  3.6.1 (MToon materials, spring bones), plus OrbitControls. No CDN needed at runtime.
* Features: 3 avatars × 15 clips (11 showcase + Boxing / Gangnam / Guitar /
  Chicken), live play/pause/scrub/speed 0.5–1.5×/loop, orbit + zoom, keyboard
  shortcuts (Space, ←/→), HUD mirroring the film (pill, counter, EN/CN title,
  progress bar), bright studio gradient floor + contact shadow. A live
  proportion panel (标准 / Q版 / 长腿 presets plus 腿 / 臂 / 躯干 / 头 sliders,
  0.5–1.9×) scales the 22 posed bones in the browser with per-bone compensation
  and uses the lowest skinned point excluding loose hair to recover source clearance.
  Negative source heights are clamped to zero. The real-time viewer runs separately from E1–E9.
* Animation data: `scripts/export_anime_web.py` bakes every (avatar × clip)
  with the Blender `bpy` pipeline and writes `assets/web/data/anim_<Avatar>.json`
  — per-frame local quaternions for the 22 mapped bones + hips local translation,
  already in **glTF model space** (`float32` arrays, base64). Export converts
  Blender armature-space pose deltas with `Rx(-90)`, derives posed globals from
  the raw VRM rest globals and stores `parent^-1 * bone` local rotations.
  In-place root + grounding z are baked in, so the character stays on its mark.
* Browser traps:
  * `vrm.update()` calls three-vrm's humanoid update which resets raw humanoid
    bones to rest every frame (T-pose even though our quats are written) → set
    `vrm.humanoid.autoUpdateHumanBones = false` before driving raw bones.
  * In the Blender scene the hips pose-bone location carries the pelvis bob /
    jump displacement; it has to be keyed alongside the 22 bone quaternions
    (the glTF export instead reads the posed hips head position directly).
  * `THREE.GLTFLoader` addons expect `../utils/BufferGeometryUtils.js`, so keep
    `vendor/loaders/GLTFLoader.js`, `vendor/utils/BufferGeometryUtils.js`,
    `vendor/controls/OrbitControls.js` in that relative layout; import map maps
    `three`, `three/addons/` and `three-vrm`.

`assets/web/models/*.vrm` are served on demand from `assets/rigs/anime/*.vrm` (no extra
disk space); `assets/web/data/` is ~1.9 MB total.

---

## 2. Environment (all on D drive)

The framework venv is `.venv/` inside this directory. It was created by cloning
an isolated Python 3.13 environment and contains `bpy 5.1.2`, `numpy`, `matplotlib`.

Python interpreter:
```
.venv\Scripts\python.exe
```

To recreate from scratch (if `.venv` is missing), keeping pip cache on D drive:
```
set PIP_CACHE_DIR=%CD%\.pip-cache
python -m venv .venv          :: any Python 3.13 works (bpy 5.1.x needs cp313)
.venv\Scripts\python.exe -m pip install -r requirements.txt
```
`bpy` wheels for cp313 exist on PyPI (5.1.x), so Blender Python works on Python 3.13
without installing the full Blender GUI. The full Blender executable is only
needed to *view* `.blend` files interactively; all loading/IK/rendering runs headless
through `bpy`.

No-C-drive guarantee: pip cache is redirected to `.pip-cache` here; results,
assets and venv are all under this D-drive project. Only the shared managed
Python base under `C:\Users\...\ .workbuddy\binaries` (pre-existing) is reused.

---

## 3. Data preparation (real-asset path)

1. **Motion** — download any Mixamo animation as BVH, e.g. Walk / Run / Jump /
   Turning / Waving to match the 5 classes in E1. Place in `assets/motions/mixamo/`.
2. **Source rig** — Mixamo characters come with a skeleton whose bones are named
   `mixamorig:*`; `config/joint_map.json` maps these to target names.
3. **Target rigs** — export a VRoid model (or any stylized rig) to FBX and place
   in `assets/rigs/target/`. For a reproducible proportion sweep, either:
   * adjust VRoid head-body parameters (8-head / ~3-head chibi / long-leg) and
     export three FBX rigs, or
   * use `config/proportions.json` bone_scale multipliers to synthesize the three
     proportions from one rig (documented, reproducible, no manual re-export).

Missing target bones (fingers, hair) are tolerated by the mapping stage; extra
target bones are left untouched.

### 3b. Real rigged GLB assets (actually present in this repo)

The "no real assets" situation is resolved: three rigged, animated models are
downloaded into `assets/rigs/real/` and used by the real-model demo.

| File | Content | Skeleton | Clips | Tris | Licence |
|---|---|---|---|---|---|
| `Xbot.glb` | Beta base mesh (mannequin joints) | `mixamorig:*`, 67 bones | 7 incl. `walk`, `run` | 49,112 | three.js r160 examples, model licence unconfirmed |
| `Soldier.glb` | Armoured sci-fi soldier, textured | `mixamorig:*`, 49 bones (main skin) | 4 incl. `Walk`, `Run` | 11,186 main body (+190 visor) | three.js r160 examples, model licence unconfirmed |
| `CesiumMan.glb` | Khronos sample character | own names, 19 bones | 1 walk | 4,672 | CC-BY 4.0 (Khronos) |

Xbot and Soldier use short Mixamo bone names in the GLB pipeline. The synthetic path uses `config/joint_map.json`. VRoid VRM files are not used for the E1–E4
metrics path: the `bpy` pip wheel ships no VRM importer, and VRMs use the
`J_Bip_*` skeleton rather than `mixamorig:*`. They appear only in the visual
anime showcase (§1c), imported through a `.glb` copy of the VRM.

Two scripts run the real-model comparison end to end:

```
build_real_demo.py    # bpy: import GLB, chibi proportions, per-frame grounding,
                      #      metrics from skinned vertices, stills + PNG sequence
compose_real_demo.py  # PIL: annotation layer, contact sheet, foot close-up, MP4
```


---

## 4. Running

Smoke test (no bpy needed):
```
.venv\Scripts\python.exe tests\smoke_test.py
```

Single retarget (fallback / synthetic motion):
```
.venv\Scripts\python.exe scripts\run_retarget.py --mode synthetic --motion walk --prop chibi --level L3_full
```

Single retarget (BVH motion, with offscreen demo render; `--rig` is optional —
without it the synthetic rig of `--prop` is used as the target):
```
.venv\Scripts\python.exe scripts\run_retarget.py --mode bvh ^
  --bvh assets\motions\mixamo\walk_test.bvh --prop chibi ^
  --level L3_full --out results\demo
```

Full experiment suite (E1–E4), writes `results/csv/results_e{1,2,3,4}.csv`:
```
.venv\Scripts\python.exe experiments\run_experiments.py all
```

Figures (black-on-white, for report/slides):
```
.venv\Scripts\python.exe experiments\make_figures.py
```

Real-asset experiment suite (E1–E4 on `Xbot.glb`, ~85 s for 142 runs over 94 configurations):
```
.venv\Scripts\python.exe experiments\run_real_experiments.py one   :: sanity, 7 cells
.venv\Scripts\python.exe experiments\run_real_experiments.py all   :: full sweep
.venv\Scripts\python.exe experiments\make_real_figures.py          :: figures + real_summary.md
```
Or the whole real-asset chain in one go (experiments -> figures -> demo -> slides -> report PDF):
```
run_all_real.bat
```
Diagnostic probes behind the real pipeline (each answers a specific question, and
the answers are quoted in the notes below):
```
.venv\Scripts\python.exe scripts\probe_ik.py        :: IK solve error per proportion
.venv\Scripts\python.exe scripts\probe_footlock.py  :: per-frame stance / drift / reach
.venv\Scripts\python.exe scripts\probe_stance.py    :: stance frame + pair counts per threshold
```

Visual demo (skeleton comparison + animated GIF + proportion plate):
```
.venv\Scripts\python.exe experiments\make_visualization.py
```
This produces `results/figures/fig_skeleton_comparison.png`,
`results/figures/demo_side_by_side.gif` (30-frame side-by-side animation,
naive left / full pipeline right) and `results/figures/fig_proportions.png`.
All three are also generated automatically as step 4 of `run_all.bat`.

3D scene in Blender (real draggable model, proposal 3.6):
```
.venv\Scripts\python.exe scripts\build_blender_demo.py
```
Builds a stylized chibi character (cylindrical body + joint spheres), bakes the
retargeted walk motion into Blender keyframes for both naive and full pipeline,
lays them side by side on a ground plane, and writes:
  results/blender/retarget_demo.blend   <- open to orbit/drag/play
  results/blender/retarget_demo.glb     <- portable glTF, import anywhere
  results/blender/frames/*.png          <- offscreen render samples

Then **double-click `open_demo.bat`** to open the .blend directly in the bundled
Blender GUI and drag-orbit the 3D characters. `run_all.bat` step 5 builds it too.

Real-model comparison (rigged GLB + baked walk, text-and-video deliverable):
```
set CHAR=Soldier.glb                                            :: or Xbot.glb
.venv\Scripts\python.exe scripts\build_real_demo.py             :: renders + metrics + .blend
.venv\Scripts\python.exe scripts\compose_real_demo.py           :: annotations + sheet + mp4
```
Open `results\blender_real\index.html` for the assembled comparison.
`scripts\render_feet.py` re-renders only the foot close-ups from a saved .blend, and
`scripts\verify_pose_match.py` re-checks that both characters share one pose.

---

## 5. Results layout
```
results/
  csv/results_e1.csv   E1 main comparison (synthetic fallback path, 45 cells)
  csv/results_e2.csv   E2 ablation (synthetic)
  csv/results_e3.csv   E3 adaptive-lock probe (synthetic)
  csv/results_e4.csv   E4 threshold sensitivity (synthetic)
  csv/real_e1.csv      E1 main comparison on Xbot.glb (45 cells)
  csv/real_e2.csv      E2 cumulative ablation on Xbot.glb (75 cells)
  csv/real_e3.csv      E3 lock-strength sweep on Xbot.glb (10 cells)
  csv/real_e4.csv      E4 stance-threshold sweep on Xbot.glb (12 cells)
  csv/real_summary.md  generated aggregate tables (this is what the report quotes)
  figures/real_e{1,2,3,4}_*.png   real-asset figures used in the slides
  figures/*.png        report/slide figures + skeleton comparison + proportion plate
  figures/demo_side_by_side.gif   30-frame side-by-side animated demo
  render/*.png         offscreen demo frames (real-asset path)
  blender/retarget_demo.blend     interactive 3D scene (procedural fallback rig)
  blender/retarget_demo.glb       portable glTF export
  blender/frames/*.png            offscreen render samples
  blender_real/index.html         real-model comparison page (open this first)
  blender_real/xbot/             Xbot run:  real_demo.mp4 / .blend,
                                 compare_sheet.png, foot_contact.png, metrics.json
  blender_real/soldier/          Soldier run: same layout (textured character)
```

## 5.1 Real-asset E1-E4 results (measured with joint and mesh data)

Source: `Xbot.glb`, 49,112 tris, Mixamo-standard rig, five real clips
(`walk` 24f, `run` 17f, `idle` 61f, `agree` 45f, `headShake` 62f). All metrics are
read from the evaluated skin, not from bone proxies. Stance thresholds
v=0.008 h=0.035 of height, calibrated by `scripts/probe_stance.py`.

### E1 - main comparison (mean over the five clips; m2 over defined clips)

| proportion | method | m2 sliding | m3 grounding (m) | m1 penetration (m) |
|---|---|---|---|---|
| standard | L0 naive | 0.2100 | 0.0042 | 0.0111 |
| standard | L1 root shift | 0.2100 | 0.0042 | 0.0111 |
| standard | L4 full | **0.0005** | **0.0000** | 0.0111 |
| chibi | L0 naive | 0.0835 | 0.4379 | 0.0558 |
| chibi | L1 root shift | 0.0835 | 0.0678 | 0.0558 |
| chibi | L4 full | **0.0008** | **0.0000** | 0.0558 |
| longleg | L0 naive | 0.1706 | 0.4703 | 0.0257 |
| longleg | L1 root shift | 0.1706 | 0.0354 | 0.0257 |
| longleg | L4 full | **0.0007** | **0.0000** | 0.0257 |

m2 is averaged over the clips where it is defined: 5 for standard, 4 for chibi and
long-leg (the 17-frame `run` crop has no consecutive stance pair there; see *What is
not measurable on this asset*). m1/m3 cover all five clips.

Note on level names: `src/retarget/real_pipeline.py::run_cell` builds
`Character(glb, clip, props[prop_key]['bone_scale'])` for every level, so the
target proportions are applied at construction to all levels (and `height_m` is
identical across L0/L1/L4 for a given clip and proportion). `L1_normalized`
therefore adds only the constant root-height shift `(leg_scale - 1) * mean hip
height`; the proportion effect is read across the proportion columns, not from an
L0→L1 ablation.

Three things the table actually says:

1. **Ankle drift depends on coverage.** The standard L0 mean is 0.2100 H over five clips.
   Walk alone scores 0.7860 H. The short-leg and long-leg means use four valid clips.
   The walk masks contain 22, 8 and 13 pairs. Height, mask duration and displacement
   all vary. L1 only shifts height, so horizontal m2 stays unchanged.
2. **Grounding is a property of the proportions.** Chibi floats 0.438 m, long-leg
   sinks 0.470 m, standard is already clean at 0.004 m. A single constant root shift
   (L1) gets chibi to 0.068 m and long-leg to 0.035 m. That shift is anthropometric,
   not fitted to the foot lows: unlike the demo's mean-of-lows shift (0.9–2.9 cm on
   the milder chibi, walk only), the L1 residue mixes a clip-dependent constant
   offset with per-frame variation. Only a per-frame correction removes it (and L4
   sets the root from the same lowest-foot quantity it is evaluated on, so its
   m3 = 0 is by construction).
3. **Arm-into-torso penetration is a property of the proportions, and no stage
   touches it.** Chibi reports 0.0558 m against 0.0111 m for standard (long-leg
   0.0257 m). With the arm chain actually shortened (upper arm and forearm ×0.6)
   the hands end beside the pelvis, inside the 0.17 m capsule measured from the
   spine-weighted skin — the capsule keeps the same radius on all three proportions
   because the torso scaling is vertical. It is flat across L0/L1/L4 on purpose:
   none of the four stages moves the arms, and a metric that changed here would
   mean the pipeline was disturbing the upper body.

### E2 - cumulative ablation (mean over 5 clips x 3 proportions; m2 over defined cells)

| stage | m2 sliding | m3 grounding (m) | m4 fidelity |
|---|---|---|---|
| L0 naive | 0.1589 | 0.3041 | 0.0000 |
| L1 root shift | 0.1589 | 0.0358 | 0.0000 |
| L2 root motion | 0.0497 | 0.0358 | 0.0000 |
| L3 foot lock | **0.0007** | 0.0360 | 0.0028 |
| L4 full | **0.0007** | **0.0000** | 0.0028 |

The two corrections are cleanly separable and each one only moves its own metric:
the L1 root-height shift moves grounding and nothing else, root motion cuts
sliding by 69 % and nothing else, the lock finishes sliding off, and L4 sets the
root from the lowest foot vertex so grounding goes 0.0360 → 0.0000 by
construction. m4 stays at exactly 0.0000 through L0-L2, and that is not a bug:
the L1 constant shift and the L2 recovered travel are *rigid translations* of the
same pose, so every end effector keeps its offset from the hips to the last bit.
The lock is the only stage that has to bend the pose, and it costs 0.0028
(0.0008 rad of rotation plus 0.0020 of height of end-effector shift, averaged over
the 15 cells) - under 0.3 % of the character, for a metric that went from 0.0497
to 0.0007.

### E3 - lock strength (walk / chibi)

| strength | 0 | 0.25 | 0.5 | 0.75 | 1.0 |
|---|---|---|---|---|---|
| m2 sliding | 0.0642 | 0.0483 | 0.0322 | 0.0161 | 0.0002 |

Linear in the requested strength by construction — the aim point is the linear
interpolation `ankle.lerp(anchor, strength)` — so the sweep shows the knob behaves
as designed; a true phase-adaptive schedule (per-frame strength) is not yet tested.

### E4 - stance thresholds (walk / chibi)

| velocity | 0.002 | 0.004 | 0.008 | 0.016 |
|---|---|---|---|---|
| stance frames L/R at h=0.035 | 5/2 | 5/5 | 10/7 | 14/10 |
| m2 sliding at h=0.035 | 0.0000 | 0.0001 | 0.0002 | 0.0003 |
| m2 sliding at h=0.05 | 0.0000 | 0.0001 | 0.0004 | **0.0679** |

The loosest gate admits 22 pairs. Its horizontal reach ratio reaches 1.0722.
The strictest gate scores zero on one pair yet averages 11.074 mm on the default
eight pairs. Independent contact labels are needed to diagnose any false locks.

### What is *not* measurable on this asset

`run` has 17 frames at 24 fps. At the default thresholds (v=0.008, h=0.035) its
stance mask is 0 left / 4 right frames on the chibi target and 2 / 3 on long-leg,
and neither mask contains a consecutive pair, so m2 is undefined for those cells:
`nan` in `real_e{1,2}.csv`, excluded from the means above, and the per-clip figure
draws no bar rather than a fake zero. m3 and m1 still report there and show the
same proportion mismatch as every other clip. Use longer clips and independently labelled contacts to study this failure.


## 5.2 Real-model demo results (measured, not asserted)

Same rig, same clip, chibi proportions (legs ×0.55 on thigh and shin, arms ×0.74
on upper arm and forearm, head ×1.38, neck ×1.12; unlisted bones such as feet keep
their standard size — these are the world factors the mesh measures, see §6);
ground contact is the lowest world-z among that character's own foot/toe skinned
vertices.

| | Xbot (30 frames) | Soldier (32 frames) |
|---|---|---|
| grounded body height | 1.51 m | 1.53 m |
| naive grounding error (mean) | 0.3701 m | 0.3514 m |
| naive float range | 0.349 – 0.394 m | 0.290 – 0.410 m |
| constant global shift only | 0.0090 m residual | 0.0290 m residual |
| per-frame root grounding | 0.0000 m | 0.0000 m |

Pose identity check (`scripts/verify_pose_match.py`): comparing 12 bone world
positions between the naive and grounded character at frames 0/9/20 gives
agreement to within `1e-5 m` on both assets (coordinates are rounded to 5 decimals
before the comparison; the script prints `0.000000 m`), so the two sides really
are one clip — the only difference is the root height.


## 5.3 Bundled Blender GUI (D drive)
A prior workstation extracted Blender 5.1.2 (Windows x64) under `blender_gui/` so you can
open `retarget_demo.blend` and orbit/drag the character — the headless `bpy` pip
package cannot show a viewport. Reinstall with:
```
.venv\Scripts\python.exe scripts\install_blender_gui.py
```
Everything stays on D drive. Launch the scene via `open_demo.bat`.

### 5.4 Viewing the real-model scenes in Blender

Double-click `open_real_demo.bat` and press `1` (Xbot) or `2` (Soldier). It runs
`blender.exe <blend> --python scripts/view_camera.py`, which frames the two
characters (target `(0, 0.10, 0.95)`, 4.6 m away, 50 mm lens, 8 deg pitch), sets
solid texture shading and turns overlays off. The same framing is saved inside
the `.blend`, so opening the file directly is also correct; `view_camera.py` is
for the workspaces and for re-framing at launch.

The `.blend` files have been through `scripts/prepare_real_scene.py`. Two
glTF-importer artefacts are invisible to the renderer but drawn by the viewport,
and both had to be removed before the GUI showed characters:

* **2 m icosphere custom shapes.** Every pose bone points `custom_shape` at an
  icosphere parked in a hidden `glTF_not_exported` collection. The viewport
  ignores the collection's visibility and draws a sphere per bone -> the file
  opens as one huge ball.
* **Octahedral bones with 44 m tails.** The importer's bone tails are garbage:
  `mixamorig:LeftLeg` measures 4452.8 in bone space, i.e. 44.5 m in world at the
  armature's 0.01 scale. With `display_type='OCTAHEDRAL'` and
  `show_in_front=True` each bone draws as a 44 m grey wedge in front of the
  character; 67 of them cover the whole viewport. Bone tails cannot be edited
  (they define the rest axes the pose animation is relative to), so the armature
  objects are hidden with `hide_set(True)` - skinning still applies (measured:
  `Beta_Surface` keeps its evaluated z range 0.50-1.88 m).

That is why offscreen renders (`_blend_check.png`) looked right the whole time
while the GUI did not. `scripts/verify_real_blend.py` re-checks the settings:
```
blender.exe -b results\blender_real\xbot\real_demo.blend --python scripts\verify_real_blend.py
```
Expect `icosphere_objects=0 custom_shapes=0`, `armatures_all_hidden=True (2/2)`,
`longest_bone_world_m` ~44.5 and `viewports` no longer reporting `zoom22.2`.
Note `view_camera_zoom` is per-viewport and was saved at 22.2 on the Animation
screen; a stale value like that draws camera view zoomed into millimetres, and
`view_camera_zoom = 0` is not "fit" either (it leaves the frame at ~45 % of the
viewport on this machine's 150 % scaling), which is why the framing uses an
explicit user-perspective view instead of `view_center_camera`.

## 6. Notes and honest limitations
* **Both CSVs now exist.** `results/csv/results_e{1,2,3,4}.csv` are the synthetic
  fallback numbers (kept as the go/no-go evidence); `results/csv/real_e{1,2,3,4}.csv`
  are the same experiments on the real rigged GLB with deformed-mesh metrics, and
  those are what §5d and the slides quote. Figures: `results/figures/real_*.png`.
* **Synthetic fallback was repaired on 2026-12-16.** `results/csv/results_e*.csv`
  were regenerated after three bugs: the target rig received `bone_scale` twice
  (built scaled *and* `retarget()` re-applied it), m2 read joint rotation vectors
  instead of FK ankle positions (so it was 0 in all 110 rows), and the two-bone IK
  wrote world-space rotations into local pose channels (its lower-bone direction
  also did not close the triangle). In the synthetic path L0 = L1 = L2 (the
  proportions are already in the stylised rig from construction), and L3's
  m3 = 0 is by construction (root set from the lowest ankle it is then evaluated
  on) — the same caveat as the real L4.
* m1 measures **arm-into-torso** penetration only (upper arm, forearm, hand sampled
  along the chain, 3D capsule distance against the spine chain). Leg-versus-leg
  penetration and full mesh-mesh collision are not covered. Legs are deliberately
  excluded from the torso test: the thigh head *is* the hip socket and sits inside
  the pelvis by construction, so including it measured anatomy, not retargeting —
  it pinned m1 to a constant 0.0630 on all three proportions before it was removed.
* m2 is measured on the ankle (Foot bone head), which is exactly the joint the lock
  pins. So L3/L4 report ~0 *by construction*; this is a fair criticism of the metric
  as a scoring function and is stated here rather than glossed over. L3's m3
  (0.0360 m) and m4 (0.0028) still carry information; at L4, m3 is zero by
  construction too (the root is set from the lowest foot vertex), so L4 is judged
  by m4 and by the definitional grounding correction itself. The E3 sweep is about
  lock strength, not m3.
* `run` cannot be measured for sliding on the chibi proportion (see §5d). It is
  reported as undefined, not as zero.
* E3 is a labelled exploratory probe, not a claimed new algorithm (proposal E3).
* Proposal promises "built-in two-bone IK constraints" in Blender; the solver here
  is a hand-written two-bone CCD written into the pose channels
  (`apply_foot_lock`). It is equivalent in purpose but it is **not** a Blender IK
  constraint, and the write-up should say so.
* The `results/blender_real/` demo video demonstrates **root grounding only**
  (§3.4). Foot locking and penetration are demonstrated numerically in the CSVs and
  figures, not in that video.

### Blender 5.1 / real-rig engineering notes (these cost real debugging time)
* `Action.fcurves` **no longer exists** in 5.1 (slotted actions). Baked glTF scale
  channels must be muted through
  `action.layers[i].strips[j].channelbags[k].fcurves`. Without muting, every
  `frame_set()` resets `pose_bone.scale`, which is why the first chibi attempt
  silently rendered a standard-proportioned character.
* The glTF importer produces **bogus bone tails** (LeftFoot tail 13.9 m up while
  its head is at 0.084 m). Never measure or edit with `bone.tail`; use bone heads
  and skinned vertices. Editing rest-pose bone heads to reshape the rig destroys
  the rigid joint parts (fingers explode) — pose-bone scale is the safe route.
* Pose scale **inherits multiplicatively**, and **the length axis differs per rig**.
  Xbot's arm chain runs along local ±X and its legs along -Y; Soldier's arms and
  legs both run along +Y. Scaling Y on an Xbot arm only flattened it — measured
  length stayed ×1.00 — and writing 0.55 into both leg bones gave 0.55 on the
  thigh but 0.55² = 0.31 on the shin, while a 1.38 head under a 1.12 neck became
  1.12 × 1.38 = 1.55; that is why the demo's chibi looked wrong (giant head, long
  arms, stubby shins) even though the numbers in the footer were right.
  `apply_bone_scale` now reads each bone's dominant child-offset axis from the
  rig, solves the local scale against the accumulated 3×3 parent transform, and
  lets unlisted bones cancel the inherited scale. Measured world factors after
  the fix: thigh 0.5500, shin 0.5500, upper arm 0.7400, forearm 0.7400, neck
  1.1200, head 1.3800, foot 1.0000 on both Xbot and Soldier; config `chibi`
  (0.6 arms, 1.9 head) hits 0.6000 / 1.9000 the same way.
* One exception, measured not hidden: `longleg` asks for `LeftFoot`/`RightFoot`
  ×0.85, but the foot's toe bone points diagonally in the foot's local frame
  (0.63·Y + 0.78·Z on Xbot), so under ×1.55 shin scaling the component already
  exceeds 0.85 and no single-axis scale can reach it — the solver returns the
  closest reachable length (measured ×0.98). In `chibi` the same solve lands on
  ×0.7000 exactly.
* The `bpy` pip wheel ships **no FFMPEG**: `render.image_settings.file_format =
  "FFMPEG"` raises `enum "FFMPEG" not found`. Render a PNG sequence and encode
  with the system `ffmpeg`.
* Ground contact must be measured **per character**: a scene-wide minimum
  silently reads the *other* character's feet and reports a fake 0.0000 m.
* `bpy.ops.export_scene.gltf(..., export_bake_animation=True)` **resets every
  pose-bone scale to (1,1,1) in memory** (and does not carry pose scale into the
  GLB). The old build exported the GLB before rendering stills/sequence, so the
  rendered video showed two standard-proportioned characters while the keyed
  `-0.37 m` controller offset remained — the right character's legs were cut off
  by the floor. `.blend` is saved before any export and is unaffected. The GLB
  export was removed; render stills/foot close-ups/sequence first.

### Pose-space traps in the foot lock (each one measured, not guessed)
* `pose_bone.matrix` is **armature** space, while `head_world` is world space. The
  glTF importer gives the armature a 0.01 scale, so a quaternion built from world
  vectors and written into `pb.matrix` permutes the rotation axes. Keep the solve in
  armature space and convert only the anchor.
* `loc, rot, sca = pb.matrix.decompose()` followed by
  `pb.matrix = LocRotScale(...)` is **not** lossless on a limb with non-uniform
  scale (chibi legs are 0.5 along the bone). The matrix is sheared, `decompose`
  returns a scale that does not reproduce it, and writing it back re-scaled the shin
  (measured 1.09 and 1.44 instead of 0.5 and 0.7), so the leg changed length
  mid-solve. Rotate the bone's own rotation channel instead.
* A foot lock must minimise **horizontal** ankle error and let the height float.
  Constraining both at once makes an anisotropically scaled thigh unsatisfiable: the
  ankle sweeps an ellipsoid, and the solver stalled 19 % short of every target
  (0.4 mm short at 2 cm, 9.7 mm at 5 cm, 15 mm at 10 cm — `scripts/probe_ik.py`).
  With the height free it converges to 0.00-0.10 mm on all three proportions.
* Rotating the shin drags the foot with it, so the sole tilts by exactly the shin's
  angle and the character ends up standing on an edge. The foot's own orientation
  has to be restored after the solve, which is also what stopped m3 from regressing
  from 0.108 to 0.214 the first time the lock was switched on.

## 7. Attribution
Borrowed assets/code acknowledged per course policy: Mixamo (Adobe), Blender
Foundation bpy, BVH/FBX motion data, VRoid models. See proposal References [1]–[5]
and [docs/asset_provenance.md](docs/asset_provenance.md) for per-file metadata and
what remains unverified.

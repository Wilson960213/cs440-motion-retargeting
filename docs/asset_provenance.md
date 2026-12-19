# Asset provenance and local import notes

This inventory lists every third-party asset and vendored library committed to the repository, what the files themselves state, and what is still unverified. It is a record of evidence, not a legal conclusion. No independent licence grant was obtained for the Mixamo motion files, the VRoid sample avatars or the two three.js character models.

## Nailong interactive viewer

The team supplied the [model and animation files](../demo/README.md) used in the display film. The model is credited to 78HongMi on Sketchfab. The two GLBs contain ten Mixamo clips. The browser adds lighting, a yellow material, eye meshes, a skeleton overlay, preview skin adjustments, limb clearance and an optional vertical floor adjustment. The standalone HTML embeds the supplied files. This record does not establish additional rights to reuse the source model.

## 1. Motion clips — `assets/motions/mixamo_glb/`

18 animation-only GLB files (66 nodes, no mesh or skin; generator `FBX2glTF v0.9.7`):

`Backflip`, `Boxing`, `Breakdance_Footwork_3`, `Breakdance_Uprock`, `Capoeira`, `Cartwheel`, `Cheering`, `Chicken_Dance`, `Climbing`, `Combo_Punch`, `Drop_Kick`, `Gangnam_Style`, `Guitar_Playing`, `Macarena_Dance`, `Salsa_Dancing`, `Salute`, `Sprint`, `Swimming`.

- Stated upstream: the [deevid-mixamo-assets](https://github.com/MisterYI/deevid-mixamo-assets/blob/main/README.md) collection, converted from Mixamo FBX downloads; the upstream README points to Adobe's terms.
- Verified locally: each file carries one animation and 66 nodes and no mesh/skin (see `review/evidence`), matching the upstream description.
- Not verified: whether these individual motion files may be redistributed on their own. Adobe's [Mixamo FAQ](https://helpx.adobe.com/creative-cloud/faq/mixamo-faq.html) covers use in projects, and [Adobe General Terms 3.6](https://www.adobe.com/legal/terms.html) limits standalone distribution apart from a finished work. Re-formatting or adding attribution does not by itself establish redistribution rights.
- Used by: the VRoid showcase film and browser viewer (`src/io/mixamo_glb.py`, `scripts/build_anime_demo.py`, `scripts/export_anime_web.py`). Not used in E1–E8.

## 2. VRoid sample avatars — `assets/rigs/anime/`

`AvatarSample_A.vrm`, `AvatarSample_B.vrm`, `AvatarSample_C.vrm` (VRM 0.x).

- Embedded VRM metadata (`extensions.VRM.meta`): `author: VRoid`, `title: AvatarSample_A/B/C`, `allowedUserName: Everyone`, `commercialUssageName: Allow`, `violentUssageName: Allow`, `sexualUssageName: Allow`, `licenseName: Other`, `otherPermissionUrl` and `otherLicenseUrl` empty. The literal `Other` with empty URLs does not identify which preset terms apply.
- Reference: pixiv's [Do VRoid Studio's sample models come with conditions of use?](https://vroid.pixiv.help/hc/en-us/articles/4402614652569-Do-VRoid-Studio-s-sample-models-come-with-conditions-of-use) lists preset A/B/C, and [VRoidPreset A–Z terms](https://vroid.pixiv.help/hc/en-us/articles/4402394424089-VRoidPreset-A-Z) allow broad use with explicit limits (for example, not relicensing sample data as CC0 and not redistributing sample data for a fee).
- Action: confirm the actual version and source of these three files and keep the original terms alongside them; do not read `Other` as a blanket prohibition.
- Used by: showcase only (`src/io/anime_rig.py`, `scripts/build_anime_demo.py`, browser viewer). Not part of E1–E8.

## 3. Rigged character models — `assets/rigs/real/`

| File | Embedded `asset` metadata | Stated distribution | Status |
|---|---|---|---|
| `Xbot.glb` | `generator: Khronos glTF Blender I/O v1.1.46`, no `copyright` field | shipped with three.js examples (r160) | three.js code is MIT; the per-model licence is not stated in the file, and three.js issue [#23089](https://github.com/mrdoob/three.js/issues/23089) lists these models separately |
| `Soldier.glb` | `generator: blendergltf v1.2.0`, `copyright: ""` | shipped with three.js examples (r160) | same as above |
| `CesiumMan.glb` | `generator: COLLADA2GLTF v2.0`, no `copyright` field | Khronos glTF sample assets | see [Khronos model licence](https://github.com/KhronosGroup/glTF-Sample-Assets/blob/main/Models/CesiumMan/LICENSE.md) (CC-BY 4.0); record attribution and modification |

- Do not summarise three.js's code licence as the licence of every bundled model.
- Used by: `Xbot.glb` is the source for E1–E8 (five clips: walk, run, idle, agree, headShake); E5–E8 and the 30 fps grounding demo also use `Soldier.glb`; `CesiumMan.glb` was inspected only.

## 4. Vendored web libraries — `assets/web/vendor/`

| File | Version | Licence header |
|---|---|---|
| `three.module.min.js`, `controls/OrbitControls.js`, `loaders/GLTFLoader.js`, `utils/BufferGeometryUtils.js` | three.js r170 (`REVISION = "170"`) | three.js MIT |
| `three-vrm.module.min.js` | `@pixiv/three-vrm-core v3.6.1` | `(c) 2019-2026 pixiv Inc.` MIT, header points to the upstream LICENSE |

These are served locally; the viewer needs no CDN at runtime.

## 5. Local import and replacement

For a public copy, establish the rights for each source file or use licensed replacements. Record the new inputs and rerun the matching checks.

1. **E1–E9 rigs.** E5–E9 also need Soldier with walk and run. Reproduce the archived numbers with the original inputs. Replacing either rig requires a new study and regenerated outputs. Replace `assets/rigs/real/Xbot.glb` with a rigged GLB whose skeleton uses the standard `mixamorig:*` names and contains clips named `walk`, `run`, `idle`, `agree`, `headShake`. `src/io/real_asset.py` matches bones by short name; `config/joint_map.json` is only used by the synthetic fallback. Then run `experiments/run_real_experiments.py all` and the tests in `xx.md` stage 0.
2. **Showcase motion.** Replace `assets/motions/mixamo_glb/*.glb` with animation-only clips you may redistribute, keeping the file names referenced by `scripts/build_anime_demo.py` and `scripts/export_anime_web.py`, or edit those lists. Re-run `python scripts/export_anime_web.py` and then `node tests/playback.mjs` and `node tests/web_clearance.mjs`. The latter checks the current body mesh layout, indexed attributes and clip names. Adjust the fixtures when replacing a model.
3. **Showcase avatars.** Replace `assets/rigs/anime/AvatarSample_{A,B,C}.vrm` with VRM 0.x models that carry clear terms, keeping the `J_Bip_*` humanoid bone names. Re-run `scripts/build_anime_blend.py`, `scripts/build_anime_demo.py` and the web export.
4. **Sanity path.** `python tests/smoke_test.py` runs without any external asset, so the baseline can be checked before assets are in place.
5. Removing files from the latest commit does not erase earlier git history; plan any history rewrite separately and only after the team has decided it is necessary.

Reported results (CSV, figures, PDF, slides) remain valid because they quote the numbers already recorded; re-rendering requires the replacement assets. For defense presentation, prefer the slides, report, rendered films and summary tables over distributing source asset files.

### Presentation derivatives

The opening video uses the existing A and B sample avatars. We adapted A's rest mesh and joint locations twice in Blender. The [pixiv terms for samples A–Z](https://vroid.pixiv.help/hc/en-us/articles/4402394424089-VRoidPreset-A-Z) describe permitted use and modification of the samples subject to conditions. They do not establish the download history of these copies. The package includes rendered examples and numerical summaries only. Keep original files and modified rigs out of the package. The motion holdout uses Sprint and the native Soldier Idle action. No new third-party character was imported.

## Dynamic defense and practice audio

[Opening](../results/defense/transfer.mp4) uses the source skeleton crop and original A/B/C salsa renders for frames 74–103. [Loop builder](../scripts/defense/loops.py) lists the ranges and inputs for each slide. The [portfolio archive](../results/portfolio/archive/) includes edited proportions and is excluded from the package.

[English rehearsal](../results/defense/rehearsal.mp3) uses local Kokoro v1.0 with the stock am_michael and af_heart voices. These are synthetic practice cues for the roles, independent of the students’ voices. [Text](talk.json) and [synthesis script](../scripts/defense/voice.py) are provided. Voice weights, temporary waveforms and personal field records are excluded.

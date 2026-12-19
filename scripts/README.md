# Reproduce the project

[Home](../README.md) · [Evidence by experiment](../results/README.md) · [答辩与提交](../docs/README.md) · [Full run log](../xx.md)

Run commands from the repository root. Choose the smallest environment for the job. The Windows examples use PowerShell and Python 3.13. On Linux and macOS, create a virtual environment with `python3.13 -m venv .venv` and activate it with `. .venv/bin/activate`.

## 1. Inspect existing results

These commands use only the Python standard library. The first checks repository links, layout and the independent review hashes. The second checks the current 12 slides, speaker handoff, timing, table cells and selected measurements.

```sh
python tests/repository.py
python tests/defense_deck.py
```

For the optional interactive VRoid player, run `python scripts/serve_web.py --no-browser` and open http://127.0.0.1:8137/ locally. Stop the server with Ctrl+C. It reads the tracked VRM files directly. The presentation videos are offline Blender renders.

## 2. Build the two delivery packages

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-defense.txt
.\.venv\Scripts\python.exe scripts/defense/package.py dist/CS440_Defense.zip
.\.venv\Scripts\python.exe scripts/defense/package.py --submission dist/CS440_Submission.zip
```

- [package.py](defense/package.py) with no arguments verifies the recorded data and decodes the existing videos. Both builds use this check. They require no Blender, CUDA, PowerPoint or model download.
- Extract the **defense ZIP** before presenting. `CS440_Stage.html` embeds the two videos. The [timed guide](../docs/defense_guide.md) covers PowerPoint playback. The ZIP includes a SHA-256 manifest for the other members.
- The **submission ZIP** has exactly the current PPTX and eight-page A4 PDF. A separate slide PDF, speaker notes file, field records, ZIP manifest and demo assets are excluded. This command does not submit anything.
- Windows shortcuts at the root open [the slides](../open_defense.bat) or [the viewer](../start_web_demo.bat). Run `open_defense.bat pdf` to open the projection PDF.

### Interactive viewer

Run `python scripts/serve_web.py` to open Nailong Motion Lab. Use `python scripts/nailong.py` to bundle the ten motions into a single offline file. For a browser smoke test, install Playwright, set `CHROME_PATH` to a local Chromium binary and run `node tests/nailong.cjs`. The older VRoid viewer remains at `/vroid.html` on the local server for E12. The demo plays authored GLB clips. Its preview solver isolates limb stretch from the child joint basis, blends the central skin seam toward the pelvis and adjusts limb poses against bounds fitted to the skinned mesh. It can change gestures. The sliders do not rerun the Blender solver.

Run `node tests/nailong_geometry.mjs 1` with Node 24 to check 2,017 authored samples across ten clips at each of four leg, arm and head settings (1/1/1, 1.35/1.30/1.20, 1.65/1.45/1.20 and 0.65/0.70/0.80). The test assigns vertices by their largest original skin weight. It checks triangles wholly in each group for forearm or hand against the body, left against right legs, opposing forearms or hands, and forearm or hand against leg. It excludes upper arms, mixed triangles at seams, containment without a surface crossing and interpolated times. Zero flagged samples cannot establish collision-free motion. Set `RAW=1` to switch off joint corrections while retaining the corrected scaling and seam weights.

### Practice and media

Run `python scripts/defense/viewers.py` to build the standalone Nailong 3D viewer and contact lab in `dist/`. The browser uses the checked-in JavaScript, models and motion data without network requests. The release also includes both edits of *Every Body Dances*. Run `python scripts/defense/side_step.py` with NumPy to synthesize the two soundtrack arrangements into `dist/music/`.

After extracting the defense bundle, open `CS440_Stage.html`. The 567-second schedule is in [presenter.json](../docs/presenter.json). Use `node tests/offline.cjs path/to/extracted/folder` with Playwright and Chromium to exercise the stage, archived prompter and synthetic ballots. Set `CHROME_PATH` for a local browser.

The 550-second rehearsal, `docs/talk.json`, voice scripts and `docs/defense.mjs` refer to the earlier presentation. The release uses the checked-in PPTX and projection PDF as the source for the current slides. The previous audio and prompter are in the bundle's archive folder.

The PPTX stores the eight original GIFs. To reuse them, run `python scripts/defense/rehearsal.py --extract work/deck/art` with a new output directory. To render from scratch, use Blender 5.1.2 from the checkout root. Run each script with `blender -b --factory-startup --python-exit-code 1 -P SCRIPT -- work/deck/render ARGS`.

- [Shoe visibility](defense/shoe_visibility.py) takes `motion`, `B motion` and `C motion` in separate runs. [Measured poses](defense/plates.py) takes `motion`. Use `python scripts/defense/loops.py work/deck` with FFmpeg in PATH to regenerate the loops and opening. Work on a copy because this refreshes the tracked MP4.
- The earlier editorial builders `node docs/defense.mjs work/deck` and `node docs/questions.mjs work/deck` use the local Codex presentation runtime (RUNTIME_NODE_MODULES, RUNTIME_PYTHON and SKILL_DIR). The main builder uses the existing 12-slide deck as a template. The earlier timeline omits the current contribution text and speaker cues. Keep its exports separate. Package checks use the stored documents directly.
- [Voice builder](defense/voice.py) takes a directory with kokoro-v1.0.onnx and voices-v1.0.bin plus a temporary directory. It uses kokoro-onnx, soundfile, NumPy and FFmpeg. `python scripts/defense/voice.py models work/deck` refreshes MP3 and SRT from [the shared script](../docs/talk.json). Both voices are synthetic. The models stay outside Git.
- With bpy 5.1.2 and NumPy, run `python scripts/defense/geometry_audit.py . work/geometry` in a separate Python process. Compare the new CSVs and summary with [the reference measurements](../results/defense/checks/geometry/). It also exercises BVH translation and two metric edge cases.

## 3. Replay E1–E4 in a separate folder

Use Python 3.13 for the Blender 5.1.2 wheel. From Windows, [setup_env.bat](../setup_env.bat) installs the full [requirements](../requirements.txt) inside `.venv`. On other systems, use `python -m pip install -r requirements.txt` in the active environment. The [Windows version list](defense/windows-py313.lock) records the original machine.

```powershell
.\.venv\Scripts\python.exe scripts/defense/reproduce.py work/replay
.\.venv\Scripts\python.exe scripts/defense/reproduce.py work/replay --compare-only
```

The first command reruns all 142 Xbot trials at 24 fps and compares every field except elapsed seconds. It checks a 1e-6 absolute tolerance. The second command compares an existing replay without importing Blender. The reference files remain under [results/csv](../results/csv/). For the synthetic path use `python tests/smoke_test.py`.

## 4. Follow an individual result

| Concern | Entry point |
|---|---|
| Bone mapping, grounding and two-bone CCD | [Real rig](../src/retarget/real_pipeline.py), [metrics](../src/metrics/real_evaluate.py), [baseline details](../docs/baseline.md) |
| Foot contact and rolling anchor | [Study](defense/study.py) and [temporal release](defense/release.py) |
| Scoring windows | [Frozen pairs](defense/fixed_pairs.py) and [contact probe instructions](../docs/xx-contact.md) |
| Flight and sensitivity | [Validation](defense/validation.py) and [explanation](../docs/validation.md) |
| Arm collisions and holdout | [Guard](defense/mesh_guard.py), [frozen evaluation](defense/holdout.py) |
| VRoid transfer and lower legs | [Transfer checks](defense/avatar_check.py), [shoe and shin audit](defense/shoe_visibility.py) and stage 27 in [xx.md](../xx.md) |
| Run a diagnostic | [IK error](diagnostics/probe_ik.py), [stance thresholds](diagnostics/probe_stance.py), [per-frame lock](diagnostics/probe_footlock.py) |
| Web playback | With Node 24 run `node tests/playback.mjs` and `node tests/web_clearance.mjs`. |
| Report, slides or film | [Report builder](../docs/build_report.py), [earlier slide builder](../docs/defense.mjs), [film rebuild](portfolio/rebuild.ps1). See [xx.md](../xx.md) for the required inputs. |

## 5. Keep historical outputs separate

The [historical Windows launchers](windows/) run from the project root even when double-clicked. `run_all.bat` rebuilds the synthetic path. `run_all_real.bat` updates tracked E1–E4 results, renders the early demo and builds the [archived slides](../docs/archive/). Both can rewrite baseline files. Run them in a disposable checkout for comparison. Use [reproduce.py](defense/reproduce.py) for an isolated numerical replay.

Some research scripts also write to tracked result directories. Check the [stage log](../xx.md) before regenerating those files. Keep intermediate renders under `work/`, delivery packages under `dist/` and private observation records under `responses/`. Never include raw character files or reusable motion tracks in the presentation package.

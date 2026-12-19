# Motion retargeting for VRoid avatars

**CS440 Computer Graphics · Group 23 · Wang Ruifan and Luo Weicheng**

[Final release](https://github.com/Wilson960213/cs440-motion-retargeting/releases/tag/cs440-final) · [A4 report](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/cs440_final_report.pdf) · [PowerPoint](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/CS440_Defense.pptx) · [Report and slides ZIP](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/CS440_Submission.zip) · [实验与提交说明](https://github.com/Wilson960213/cs440-motion-retargeting/tree/cs440-final/docs)

## Try the interactive demo

**[Download Anime Motion Lab](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/Anime_Motion_Lab.html)** and open the saved HTML in desktop Chrome or Edge with WebGL 2. No server, Python or Blender is required. Select **Salsa** and switch between **A**, **B** and **C** to compare the same movement. Drag to orbit, scroll to zoom and press Space to pause. Expand **骨骼比例实验** to test changes in leg length.

[![Anime Motion Lab with avatar A performing Salsa](docs/interactive_viewer.jpg)](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/Anime_Motion_Lab.html)

The viewer replays rotations and hip translations exported from Blender. The sliders affect only the preview. For measured contact windows, download the separate **[contact lab](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/CS440_Lab.html)**, select **E7 Contact** and switch the foot band between 10, 20 and 30 mm.

| Material | What to open |
|---|---|
| Interactive presentation | [12 slides with two videos](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/CS440_Stage.html). Press Space on slides 2 and 7. Press P on an extended desktop for speaker notes. |
| Every Body Dances | [Full edit · 104 s](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/Every_Body_Dances_104s.mp4) · [Short edit · 44 s](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/Every_Body_Dances_44s.mp4) · [Side Step soundtrack](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/Side_Step_BGM.mp3) |
| Evidence and source | [E1–E12 results](https://github.com/Wilson960213/cs440-motion-retargeting/tree/cs440-final/results) · [Reproduction](https://github.com/Wilson960213/cs440-motion-retargeting/tree/cs440-final/scripts) · [Viewer source](https://github.com/Wilson960213/cs440-motion-retargeting/tree/cs440-final/assets/web) · [Asset credits](https://github.com/Wilson960213/cs440-motion-retargeting/tree/cs440-final/docs/asset_provenance.md) |
| Original film | [Team video](results/demo/cs440_demo_every_body_dances.mp4) · [Render scripts and assets](demo/) |

## What changes when the foot rolls?

Can a shoe slide while the ankle stays still? In one Xbot step the ankle travelled **0.07 mm** while a point on the sole moved **14.09 mm**. We let the ankle move as the foot rolls. The sole then moved **1.44 mm** on the same pair of frames. [Watch the 22-second comparison](results/defense/Slide_07_Sole.mp4) or inspect [the measured pairs](results/defense/pairs.csv).

![Mixamo joint positions on the left and VRoid Avatar A on the right at salsa frame 92](results/portfolio/source_target.jpg)

We transfer 22 joint rotations and scale hip travel for 3 original VRoid avatars. The image shows a Blender render of Avatar A. We use Xbot and Soldier for the controlled proportion tests. Short and long legs use pose-bone scaling. [Measured shin lengths](results/defense/checks/geometry/segments.csv) vary as the knee bends. They do not represent independently modelled characters.

## Course files and presentation

- The [eight-page report](docs/cs440_final_report.pdf) links to the demos on page 1. [Projection PDF](docs/CS440_Slides.pdf) · [PowerPoint with speaker notes](docs/CS440_Defense.pptx) · [Course requirements](docs/course_requirements.md).
- The [offline presentation ZIP](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-final/CS440_Defense.zip) includes the [slide 2](results/defense/Slide_02_Transfer.mp4) and [slide 7](results/defense/Slide_07_Sole.mp4) films as separate MP4s for PowerPoint. The [speaker guide](docs/defense_guide.md) budgets 9 min 27 s. The archive folder contains an earlier rehearsal.
- [Six Q&A slides](docs/CS440_QA.pptx) · [Bilingual Q&A](docs/cs440_qa_prep.md) · [Evidence and limitations](docs/closeout.md) · [Project log](xx.md).

## Rebuild from recorded evidence

From the repository root, use a Python 3.13 virtual environment. Packaging needs no Blender installation or GPU. The viewer builder uses only the Python standard library. Both ZIP builds check the slides against the recorded results.

```sh
python scripts/defense/viewers.py
python -m pip install -r requirements-defense.txt
python scripts/defense/package.py dist/CS440_Defense.zip
python scripts/defense/package.py --submission dist/CS440_Submission.zip
```

For direct verification, run `python tests/defense_deck.py` with the standard library. To replay the 142 Blender trials, follow the [reproduction guide](scripts/README.md). To explore the separate browser viewer, run `python scripts/serve_web.py` and open the local address it prints.

## What the evidence supports

| Question | Observation | Scope |
|---|---|---|
| How much did sole drift fall? | [7.87 → 1.21 mm](results/defense/surface.csv) with target timing. [24.41 → 23.01 mm](results/defense/extension/rescore.csv) with source timing. | Six equally weighted walks. Changing the contact rule changes the reduction from 84.6% to 5.8%. Neither rule uses human labels. |
| How much can we reduce arm overlap? | [74/249 → 0/249 frames](results/defense/checks/mesh_guard.csv) as the wrist limit rises from 40 to 125 mm. | Peak wrist shift reached 107.04 mm. The frozen settings still leave [3/183 hits](results/defense/checks/holdout.csv) on held-out motions. |
| What transfers to VRoid? | [45 avatar–motion combinations](results/defense/checks/avatars.csv), 3,807 frames. Grounding the soles closes a 51.43 mm mean gap on A’s salsa. | The two legs can still intersect. We found hits on [30/121 frames for A](results/defense/checks/shoe_A.csv), [38/121 for B](results/defense/checks/shoe_B.csv) and [29/121 for C](results/defense/checks/shoe_C.csv). |

[Experiment map and scope](results/README.md) · [Proposal](docs/cs440_project_proposal.pdf) · [Related work](docs/references.md) · [Original technical notes](docs/baseline.md) · [Independent review at 08f4767](review/CS440_Review.md)

## Credits and distribution

The project uses Blender, Adobe Mixamo motions, pixiv VRoid samples, three.js examples and three-vrm. See [sources and permissions](docs/asset_provenance.md) before reusing the assets. Original model files, reusable animation tracks, Blender scenes and raw renders stay out of both delivery packages. The repository itself contains previously tracked third-party assets.

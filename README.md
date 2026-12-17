# Motion retargeting for VRoid avatars

**CS440 Computer Graphics · Group 23 · Wang Ruifan and Luo Weicheng**

[中文答辩指南](docs/README.md) · [Slides](docs/CS440_Defense.pptx) · [Projection PDF](docs/CS440_Slides.pdf) · [A4 report](docs/cs440_final_report.pdf) · [Experiment index](results/README.md) · [Reproduction](scripts/README.md)

Can a shoe slide while the ankle stays still? In one Xbot step the ankle travelled **0.07 mm** while a point on the sole moved **14.09 mm**. We let the ankle move as the foot rolls. The sole then moved **1.44 mm** on the same pair of frames. [Watch the 20-second comparison](results/defense/contact.mp4) or inspect [the measured pairs](results/defense/pairs.csv).

![Mixamo joint positions on the left and VRoid Avatar A on the right at salsa frame 92](results/portfolio/source_target.jpg)

We transfer 22 joint rotations and scale hip travel for 3 original VRoid avatars. The image shows a Blender render of Avatar A. We use Xbot and Soldier for the controlled proportion tests. Short and long legs use pose-bone scaling. [Measured shin lengths](results/defense/checks/geometry/segments.csv) vary as the knee bends. They do not represent independently modelled characters.

## Present or submit

Use the files on [the defense branch](https://github.com/Wilson960213/cs440-motion-retargeting/pull/9). The [baseline slides](docs/archive/) cover E1–E4 only.

| Task | Start here |
|---|---|
| Present the 12 slides | [Deck with notes](docs/CS440_Defense.pptx) or `open_defense.bat` on Windows. The [speaker guide](docs/defense_guide.md) budgets 9 min 10 s including both videos. |
| Play offline | Build the ZIP below, extract it and open `CS440_Stage.html`. Space plays the 7 s clip on slide 2 and the 20 s clip on slide 7. The PPTX contains eight GIFs. Play [transfer](results/defense/transfer.mp4) and [contact](results/defense/contact.mp4) separately when using PowerPoint. |
| Rehearse | Open `CS440_Prompter.html` beside `rehearsal.mp3` after extraction. The [two synthetic voices](results/defense/rehearsal.mp3) change at 3:35. Use `CS440_Field.html` for live timing. |
| Answer questions | [Six separate slides](docs/CS440_QA.pptx) or [Q&A PDF](docs/CS440_QA.pdf). [Bilingual Q&A](docs/cs440_qa_prep.md) and [rehearsal checklist](docs/rehearsal_checklist.md). The offline lab and its 60 s film are optional. |
| Prepare the course hand-in | [Course requirements](docs/course_requirements.md) and [8-page report](docs/cs440_final_report.pdf). The submission ZIP below holds only the current PPTX and A4 PDF. |
| Review outstanding work | [Findings and evidence](docs/closeout.md), [asset provenance](docs/asset_provenance.md) and [stage log](xx.md). |

## Rebuild from recorded evidence

From the repository root, use a Python 3.13 virtual environment. Packaging needs no Blender installation or GPU. Both commands validate the presentation against the recorded results.

```sh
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

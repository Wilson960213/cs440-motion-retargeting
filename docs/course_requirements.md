# CS440 Final Project — course requirements and how this repo maps to them

Source: `final_project_grade_policy_CG-(EX1)_261017.pdf` (CS440 Moodle, 2026-10-17),
the Moodle announcement "Final report submission" (2026-12-14) and "Schedule for the
final project presentation" (2026-12-10).
The original policy PDF is course material and is not redistributed here; this file is
a working summary for the repo.

## Grading

Final Project = **40 %** of the course, split as:

| Component | Weight |
|---|---|
| Implementation | 15 % |
| Writing | 15 % |
| Presentation | 10 % |

## Project options (policy)

1. Implementation and experimental validation of an existing CG system / algorithm
2. Novel application and implementation of an existing CG system / algorithm
3. Creating a novel CG model / algorithm

This project takes **option 2** (novel application + experimental validation), as stated
in the submitted proposal (`docs/cs440_project_proposal.pdf`).

## Checkpoints and deadlines

| Item | Requirement | Deadline | Where it lives |
|---|---|---|---|
| Submission 1 — 1st checkpoint | Proposal: two-page brief report or 5-min video | 2026-11-30 23:59 UTC+8 | `docs/cs440_project_proposal.pdf` / `.md` |
| Submission 2 — final report | Slides + A4-page document (+ optional demo video), sections: introduction, related work, methods, results, discussion | 2026-12-20 23:59 UTC+8 | `docs/CS440_Defense.pptx`, `docs/cs440_final_report.pdf`, demo videos under `results/` |
| Submission 2 — presentation | Final project presentation, last two sessions (Dec 17–18) | our slot: **Day 2 (Dec 18), 15:30–18:20, room N319, Group 23, order 19** | `docs/CS440_Defense.pptx`, `docs/cs440_qa_prep.md` |

The policy allows open-source code with proper acknowledgement.
The submitted proposal records instructor approval for Group 23 to work as a pair.
There is no separate approval record in this checkout.

**Submission channel (final report, from the 2026-12-14 announcement):**
Dropbox request link https://www.dropbox.com/request/v0dlruxkx093770hkc6o —
slides + A4-page document (+ optional demo video), **one single set of files per
group**, uploaded by a group member after the presentation (the upload page asks
for name + email).

## Presentation (Evaluation 2)

- **When/where:** last two sessions, Dec 17–18. Our slot is **Day 2 (Dec 18)
  15:30–18:20, room N319, Group 23, order 19** — 7th of 10 groups on Day 2.
- **Length:** not stated in the policy or announcements. Day 2 has 10 groups in
  170 min → about **17 min per group on average** (incl. Q&A). Our own rehearsal
  target: 10 min talk + Q&A (`docs/cs440_qa_prep.md`).
- **Content:** the report must have introduction, related work, methods, results
  and discussion; the 12-slide deck follows that order and has speaker notes on
  every slide.
- Evaluated per team (Presentation = 10 % of the course, inside the 40 % final
  project).

## Deliverables in this repo

| Deliverable | Path |
|---|---|
| Final slides (12 slides, speaker notes on every slide) | `docs/CS440_Defense.pptx` |
| Final report (A4, 8 pages) + HTML source | `docs/cs440_final_report.pdf`, `docs/cs440_final_report.html` |
| Report builder and presenter data | [PDF builder](build_report.py) · [Notes and timing](presenter.json) |
| Interactive demo | [Nailong 3D viewer](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-nailong/Nailong_Motion_Lab.html) · [Contact lab](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-nailong/CS440_Lab.html) · [Interactive slides](https://github.com/Wilson960213/cs440-motion-retargeting/releases/download/cs440-nailong/CS440_Stage.html) |
| Presentation runbook and Q&A prep | [Timed guide](defense_guide.md), [Q&A](cs440_qa_prep.md) |
| Films on slides 2 and 7 | [Transfer](../results/defense/Slide_02_Transfer.mp4) and [sole drift](../results/defense/Slide_07_Sole.mp4), 22 seconds each |
| Optional follow-up | [60-second film](../results/defense/extension/showcase.mp4) and [offline lab](../results/defense/extension/CS440_Lab.html) in the same folder |
| Reproduction and verification | [Stage log](../xx.md), [offline packaging](../scripts/defense/package.py) |
| Submitted proposal (checkpoint 1) | `docs/cs440_project_proposal.pdf`, `docs/cs440_project_proposal.md` |
| Earlier demo videos | `results/blender_anime/anime_demo.mp4`, `results/blender_real/xbot/real_demo.mp4`, `results/blender_real/soldier/real_demo.mp4` |
| Code | `src/`, `experiments/`, `scripts/`, `config/`, `tests/` |
| Results (CSVs, figures) | `results/csv/`, `results/figures/` |
| Implementation and execution | [Baseline methods](baseline.md), [commands](../scripts/README.md), [E1–E12 evidence](../results/README.md) |

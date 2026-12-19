"""
E1-E4 on the real rigged assets (proposal section 4).

E1 main comparison   5 Mixamo-standard clips x 3 proportions x 3 methods = 45 cells
E2 ablation          same grid x 5 cumulative levels = 75 cells
E3 lock-strength     phase strength sweep on walk/run x chibi = 10 cells
E4 threshold sweep   stance velocity x height thresholds on walk x chibi = 12 cells

Source asset: Xbot.glb (49k tri, mixamorig:* skeleton) because it ships five real
clips; Soldier.glb (11k tri, textured) is used by the demo deliverables.

Usage:
  .venv\\Scripts\\python.exe experiments\\run_real_experiments.py one
  .venv\\Scripts\\python.exe experiments\\run_real_experiments.py all
"""
from __future__ import annotations

import csv
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.io.real_asset import clear_scene
from src.retarget import real_pipeline

CONFIG = os.path.join(ROOT, "config")
RESULTS = os.path.join(ROOT, "results", "csv")
os.makedirs(RESULTS, exist_ok=True)

GLB = "Xbot.glb"
CLIPS = ["walk", "run", "idle", "agree", "headShake"]
PROPS_KEYS = ["standard", "chibi", "longleg"]
E1_METHODS = ["L0_naive", "L1_normalized", "L4_full"]
E2_LEVELS = real_pipeline.LEVELS

with open(os.path.join(CONFIG, "proportions.json"), encoding="utf8") as f:
    PROPS = json.load(f)
with open(os.path.join(CONFIG, "params.json"), encoding="utf8") as f:
    PARAMS = json.load(f)
REAL = PARAMS["real"]


def cell_params(lock_strength: float | None = None, stance: dict | None = None) -> dict:
    return {
        "legacy_scale": True,  # frozen Xbot reference only; see E5 for safe scaling
        "stance": stance or REAL["stance"],
        "foot_lock": {"strength": lock_strength if lock_strength is not None
                      else PARAMS["foot_lock"]["strength"]},
        "grounding": {"enabled": True},
    }


def run_cell(clip: str, prop: str, level: str, params: dict, verbose: bool = False) -> dict:
    clear_scene()
    t0 = time.time()
    row = real_pipeline.run_cell(GLB, clip, prop, PROPS, level, params,
                                 tag=f"{clip}_{prop}", verbose=verbose)
    row["seconds"] = round(time.time() - t0, 2)
    print(f"  {clip:10s} {prop:9s} {level:15s} "
          f"m1={row['m1_penetration']:.4f} m1g={row['m1_ground_penetration_m']:.3f} "
          f"m2={row['m2_foot_sliding']:.4f} m3={row['m3_grounding_m']:.4f} "
          f"m4r={row['m4_rotation_error']:.3f}  ({row['seconds']}s)")
    return row


def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        print(f"skip empty {name}")
        return
    path = os.path.join(RESULTS, name)
    with open(path, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path} ({len(rows)} rows)")


def run_e1() -> None:
    rows = []
    for clip in CLIPS:
        for prop in PROPS_KEYS:
            for level in E1_METHODS:
                rows.append(run_cell(clip, prop, level, cell_params()))
    write_csv("real_e1.csv", rows)


def run_e2() -> None:
    rows = []
    for clip in CLIPS:
        for prop in PROPS_KEYS:
            for level in E2_LEVELS:
                rows.append(run_cell(clip, prop, level, cell_params()))
    write_csv("real_e2.csv", rows)


def run_e3() -> None:
    rows = []
    for strength in REAL["e3_lock_strength"]:
        for clip in ("walk", "run"):
            row = run_cell(clip, "chibi", "L4_full", cell_params(lock_strength=strength))
            row["lock_strength"] = strength
            rows.append(row)
    write_csv("real_e3.csv", rows)


def run_e4() -> None:
    rows = []
    sweep = REAL["e4_sweep"]
    for v in sweep["velocity_threshold"]:
        for h in sweep["height_threshold"]:
            stance = {"velocity_threshold": v, "height_threshold": h}
            row = run_cell("walk", "chibi", "L4_full", cell_params(stance=stance))
            row["velocity_threshold"] = v
            row["height_threshold"] = h
            rows.append(row)
    write_csv("real_e4.csv", rows)


def run_one() -> None:
    for level in real_pipeline.LEVELS:
        run_cell("walk", "chibi", level, cell_params(), verbose=True)
    for prop in ("standard", "longleg"):
        run_cell("walk", prop, "L0_naive", cell_params(), verbose=True)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    t0 = time.time()
    if which in ("all", "e1"):
        print("== E1 main comparison ==")
        run_e1()
    if which in ("all", "e2"):
        print("== E2 ablation ==")
        run_e2()
    if which in ("all", "e3"):
        print("== E3 lock strength ==")
        run_e3()
    if which in ("all", "e4"):
        print("== E4 stance thresholds ==")
        run_e4()
    if which == "one":
        print("== sanity cell ==")
        run_one()
    print(f"done in {time.time() - t0:.1f}s")

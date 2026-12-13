"""
E1-E4 experiments (proposal section 4).

E1 main comparison   : 5 motions x 3 proportions x 3 methods = 45 cells
E2 ablation          : cumulative stages mapping / +normalize / +foot lock / +grounding
E3 exploratory probe : phase-adaptive foot-lock strength (secondary)
E4 sensitivity       : sweep stance velocity + height thresholds

Every configuration uses the same random seed and frame range (fair
comparison). All results are written to results/csv/*.csv.
"""
from __future__ import annotations

import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.skeleton import Skeleton
from src.io import synthetic
from src.retarget import pipeline
from src.metrics import evaluate

CONFIG = os.path.join(ROOT, "config")
RESULTS = os.path.join(ROOT, "results", "csv")
os.makedirs(RESULTS, exist_ok=True)


def load_json(name: str) -> dict:
    with open(os.path.join(CONFIG, name), encoding="utf8") as f:
        return json.load(f)


JOINT_MAP = load_json("joint_map.json")
PROPS = load_json("proportions.json")
PARAMS = load_json("params.json")
PAIRS = pipeline.load_joint_map(JOINT_MAP)

METHODS = ["L0_naive", "L1_mapping", "L3_full"]  # proposal E1: naive / mapping only / full
ABLATION = ["L1_mapping", "L2_normalize", "L3_full"]


def run_cell(motion_name: str, prop_key: str, level: str, params: dict | None = None) -> dict:
    params = params or PARAMS
    motion = synthetic.make_motion(motion_name, PARAMS["frame_range"][1], PARAMS["motion_fps"])
    src = synthetic.make_standard_rig("standard")
    tgt = synthetic.make_stylized_rig(PROPS[prop_key], prop_key)
    result = pipeline.retarget(motion, src, tgt, JOINT_MAP, PROPS[prop_key], params, level)
    m = evaluate.evaluate_motion(motion, result, src, tgt, PAIRS,
                                 motion["stance_L"], motion["stance_R"])
    return {"motion": motion_name, "proportion": prop_key, "level": level, **m}


def write_csv(name: str, rows: list[dict]) -> None:
    if not rows:
        return
    path = os.path.join(RESULTS, name)
    with open(path, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {path} ({len(rows)} rows)")


def run_e1() -> None:
    rows = []
    for motion in synthetic.MOTION_CLASSES:
        for prop in ("standard", "chibi", "longleg"):
            for method in METHODS:
                rows.append(run_cell(motion, prop, method))
    write_csv("results_e1.csv", rows)


def run_e2() -> None:
    rows = []
    for motion in synthetic.MOTION_CLASSES:
        for prop in ("standard", "chibi", "longleg"):
            for level in ABLATION:
                rows.append(run_cell(motion, prop, level))
    write_csv("results_e2.csv", rows)


def run_e3() -> None:
    rows = []
    for strength in PARAMS["e3_lock_strength"]:
        p = dict(PARAMS)
        p["foot_lock"] = {**PARAMS["foot_lock"], "strength": strength}
        for motion in ("walk", "run"):
            row = run_cell(motion, "chibi", "L3_full", p)
            row["lock_strength"] = strength
            rows.append(row)
    write_csv("results_e3.csv", rows)


def run_e4() -> None:
    rows = []
    for v in PARAMS["e4_sweep"]["velocity_threshold"]:
        for h in PARAMS["e4_sweep"]["height_threshold"]:
            p = dict(PARAMS)
            p["stance"] = {"velocity_threshold": v, "height_threshold": h}
            # stance mask must be recomputed with the swept thresholds
            motion = synthetic.make_motion("walk", PARAMS["frame_range"][1], PARAMS["motion_fps"])
            sL, sR = synthetic.detect_stance_from_motion(motion, v, h)
            motion["stance_L"], motion["stance_R"] = sL, sR
            src = synthetic.make_standard_rig("standard")
            tgt = synthetic.make_stylized_rig(PROPS["chibi"], "chibi")
            result = pipeline.retarget(motion, src, tgt, JOINT_MAP, PROPS["chibi"], p, "L3_full")
            m = evaluate.evaluate_motion(motion, result, src, tgt, PAIRS, sL, sR)
            rows.append({"velocity_threshold": v, "height_threshold": h, **m})
    write_csv("results_e4.csv", rows)


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "e1"):
        run_e1()
    if which in ("all", "e2"):
        run_e2()
    if which in ("all", "e3"):
        run_e3()
    if which in ("all", "e4"):
        run_e4()
    print("done")

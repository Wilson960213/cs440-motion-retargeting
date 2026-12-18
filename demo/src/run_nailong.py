"""Run the project's real pipeline (L0-L4) on the Nailong stress-test rig.
Nailong is already an extreme chibi proportion, so its bone_scale is identity:
L0 = raw Mixamo clip applied to the Nailong rig; L1 adds nothing (leg_scale 1.0);
L2/L3/L4 add root motion recovery, foot lock and per-frame grounding.
"""
import csv, json, os, sys, time

_HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.isdir(os.path.join(os.path.dirname(_HERE), "assets")):  # repo: <framework>/demo/src
    _DEMO_DIR = os.path.dirname(_HERE)
    REPO = os.path.abspath(os.path.join(_DEMO_DIR, "..", ".."))
    WORK = os.path.join(_DEMO_DIR, "assets", "data")
    GLB = os.path.join(_DEMO_DIR, "assets", "models", "nailong", "nailong.glb")
else:
    REPO = r"D:\workbuddy-projects\2026-11-27-15-34-04\cg_project\framework"
    WORK = r"D:\workbuddy-projects\2026-11-27-15-34-04\_nailong_work"
    GLB = os.path.join(WORK, "nailong.glb")
sys.path.insert(0, REPO)
os.chdir(REPO)

from src.io.real_asset import clear_scene
from src.retarget import real_pipeline

with open(os.path.join(REPO, "config", "params.json"), encoding="utf8") as f:
    PARAMS = json.load(f)
REAL = PARAMS["real"]
PROPS = {"nailong": {"head_body_ratio": 2.0, "description": "Nailong extreme chibi stress test (native rig, no bone scaling)", "bone_scale": {}}}
CLIPS = ["walk", "run", "idle", "agree", "headShake"]
LEVELS = real_pipeline.LEVELS
OUT = os.path.join(WORK, "nailong_metrics.csv")


def cell_params(lock_strength=None, stance=None):
    return {
        "stance": stance or REAL["stance"],
        "foot_lock": {"strength": lock_strength if lock_strength is not None else PARAMS["foot_lock"]["strength"]},
        "grounding": {"enabled": True},
    }


def main():
    if "--" in sys.argv:
        which = sys.argv[sys.argv.index("--") + 1] if len(sys.argv) > sys.argv.index("--") + 1 else "all"
    else:
        which = sys.argv[1] if len(sys.argv) > 1 else "all"
    rows = []
    t0 = time.time()
    for clip in CLIPS:
        for level in LEVELS:
            if which != "all" and clip != which:
                continue
            clear_scene()
            t1 = time.time()
            row = real_pipeline.run_cell(GLB, clip, "nailong", PROPS, level, cell_params(),
                                         tag=f"{clip}_nailong", verbose=(level == "L0_naive"))
            row["seconds"] = round(time.time() - t1, 2)
            row["step"] = which
            rows.append(row)
            print(f"  {clip:10s} {level:15s} m1={row['m1_penetration']:.4f} m1g={row['m1_ground_penetration_m']:.3f} "
                  f"m2={row['m2_foot_sliding']:.4f} m3={row['m3_grounding_m']:.4f} "
                  f"m4r={row['m4_rotation_error']:.3f} ({row['seconds']}s)", flush=True)
            # persist incrementally
            if which == "all":
                with open(OUT, "w", newline="", encoding="utf8") as f:
                    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                    w.writeheader(); w.writerows(rows)
    print("done in", round(time.time() - t0, 1), "s", "rows", len(rows))


if __name__ == "__main__":
    main()

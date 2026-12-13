"""
End-to-end retargeting CLI (proposal section 3.6 orchestration).

Usage (with framework .venv):
  python scripts/run_retarget.py --config config --motion walk --prop chibi \
      --level L3_full --mode synthetic --out results/demo

For real assets, pass --mode bvh --bvh path/to/mixamo.bvh --rig path/to/rig.fbx.
The pipeline loads the motion, builds the target proportion, runs the selected
retargeting level, evaluates all four metrics, and (in bpy mode) renders an
offscreen demo.
"""
from __future__ import annotations

import argparse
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


def load_json(path: str) -> dict:
    with open(path, encoding="utf8") as f:
        return json.load(f)


def build_rigs(prop_cfg: dict, prop_key: str):
    src = synthetic.make_standard_rig("standard")
    tgt = synthetic.make_stylized_rig(prop_cfg[prop_key], prop_key)
    return src, tgt


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=os.path.join(ROOT, "config"))
    ap.add_argument("--motion", default="walk", choices=synthetic.MOTION_CLASSES)
    ap.add_argument("--prop", default="chibi", choices=["standard", "chibi", "longleg"])
    ap.add_argument("--level", default="L3_full", choices=pipeline.LEVELS)
    ap.add_argument("--mode", default="synthetic", choices=["synthetic", "bvh"])
    ap.add_argument("--bvh", default=None)
    ap.add_argument("--rig", default=None)
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "demo"))
    args = ap.parse_args()

    joint_map = load_json(os.path.join(args.config, "joint_map.json"))
    prop_cfg = load_json(os.path.join(args.config, "proportions.json"))
    params = load_json(os.path.join(args.config, "params.json"))
    pairs = pipeline.load_joint_map(joint_map)

    os.makedirs(args.out, exist_ok=True)

    tgt_arm = None
    if args.mode == "bvh":
        if not args.bvh:
            ap.error("--bvh is required in bvh mode")
        from src.io import bpy_loader
        motion = bpy_loader.load_bvh(args.bvh)
        src_rig = synthetic.make_standard_rig("standard")
        if args.rig:
            tgt_rig = bpy_loader.load_fbx_rig(args.rig)
            # keep a handle to the Blender armature for offscreen rendering
            tgt_arm = next((o for o in __import__("bpy").context.scene.objects if o.type == "ARMATURE"), None)
        else:
            tgt_rig = synthetic.make_stylized_rig(prop_cfg[args.prop], args.prop)
    else:
        motion = synthetic.make_motion(args.motion, params["frame_range"][1], params["motion_fps"])
        src_rig, tgt_rig = build_rigs(prop_cfg, args.prop)

    result = pipeline.retarget(motion, src_rig, tgt_rig, joint_map, prop_cfg[args.prop],
                               params, level=args.level)

    metrics = evaluate.evaluate_motion(
        motion, result, src_rig, tgt_rig, pairs,
        motion["stance_L"], motion["stance_R"], rig_height=1.0)

    payload = {
        "motion": args.motion, "proportion": args.prop, "level": args.level,
        "mode": args.mode, "metrics": metrics,
    }
    out_path = os.path.join(args.out, "result.json")
    with open(out_path, "w", encoding="utf8") as f:
        json.dump(payload, f, indent=2)
    print(json.dumps(payload, indent=2))
    print(f"\nsaved -> {out_path}")

    if args.mode == "bvh" and tgt_arm is not None:
        # 3.6 render demo frames offscreen from the retargeted motion
        from src.io import bpy_loader
        frames = bpy_loader.render_offscreen(tgt_arm, result, args.out, params)
        print(f"rendered {len(frames)} demo frames -> {args.out}")


if __name__ == "__main__":
    main()

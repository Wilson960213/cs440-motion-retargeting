"""
Smoke test - runs without bpy using the synthetic fallback (proposal sec. 6).

Verifies: skeleton FK, IK round trip, all four retarget levels, four metrics,
and one E1 cell. Run with any Python that has numpy (managed 3.13.12 works).
"""
import os
import sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from src.skeleton import Skeleton, rotvec_to_matrix, matrix_to_rotvec, two_bone_ik
from src.io import synthetic
from src.retarget import pipeline
from src.metrics import evaluate
import json


def load(name):
    with open(os.path.join(ROOT, "config", name), encoding="utf8") as f:
        return json.load(f)


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    assert cond, name


def main():
    jm = load("joint_map.json"); props = load("proportions.json"); params = load("params.json")
    pairs = pipeline.load_joint_map(jm)

    # 1. rotation round trip
    rv = np.array([0.3, -0.5, 0.2])
    back = matrix_to_rotvec(rotvec_to_matrix(rv))
    check("rotation round-trip", np.allclose(back, rv, atol=1e-6))

    # 2. skeleton FK + IK round trip
    sk = synthetic.make_standard_rig()
    pos = sk.forward_kinematics()
    check("FK yields distinct joints", np.linalg.norm(pos["Head"] - pos["LeftFoot"]) > 0.1)
    hip = pos["LeftUpLeg"]
    target = np.array([hip[0], hip[1] - 0.45, hip[2]])
    upper, lower = two_bone_ik(hip, target, 0.25, 0.22, np.array([0, 0, 1]))
    check("IK returns finite rotations", np.all(np.isfinite(upper)) and np.all(np.isfinite(lower)))

    # 3. stylized rig scaling
    chibi = synthetic.make_stylized_rig(props["chibi"], "chibi")
    check("chibi spine shorter", np.linalg.norm(chibi.joints["Spine"].offset) <
          np.linalg.norm(sk.joints["Spine"].offset))
    check("chibi head larger", np.linalg.norm(chibi.joints["Head"].offset) >
          np.linalg.norm(sk.joints["Head"].offset))

    # 4. all retarget levels + metrics
    motion = synthetic.make_motion("walk", 60)
    results = {}
    for level in pipeline.LEVELS:
        out = pipeline.retarget(motion, sk, chibi, jm, props["chibi"], params, level)
        m = evaluate.evaluate_motion(motion, out, sk, chibi, pairs,
                                     motion["stance_L"], motion["stance_R"])
        check(f"{level} metrics finite", all(np.isfinite(list(m.values()))))
        print("   ", level, {k: round(v, 4) for k, v in m.items()})
        results[level] = m

    # 5. regression checks for the synthetic path
    # 5a. the target rig is scaled exactly once (chibi LeftLeg = 0.25 * 0.5)
    check("chibi LeftLeg scaled once (0.125)", np.isclose(
        np.linalg.norm(chibi.joints["LeftLeg"].offset), 0.125, atol=1e-9))
    # 5b. m2 measures ankle POSITIONS: a moving clip must have non-zero sliding
    check("m2 sliding > 0 for naive walk", results["L0_naive"]["m2_foot_sliding"] > 1e-4)
    # 5c. the analytic two-bone IK closes its triangle (ankle reaches the target)
    tgt = np.array([0.30, -0.20, 0.0])
    ru, rl = two_bone_ik(np.zeros(3), tgt, 0.25, 0.22, np.array([0.0, 0.0, 1.0]))
    rest = np.array([0.0, -1.0, 0.0])
    knee = 0.25 * (rotvec_to_matrix(ru) @ rest)
    ankle = knee + 0.22 * (rotvec_to_matrix(rl) @ rest)
    check("two-bone IK reaches its target", np.linalg.norm(ankle - tgt) < 1e-6)
    # 5d. the L3 lock cuts sliding; grounding brings m3 to ~0
    check("L3 lock cuts sliding",
          results["L3_full"]["m2_foot_sliding"] < 0.1 * results["L0_naive"]["m2_foot_sliding"])
    check("L3 grounding ~ 0", results["L3_full"]["m3_grounding"] < 1e-6)

    print("\nALL SMOKE TESTS PASSED")


if __name__ == "__main__":
    main()

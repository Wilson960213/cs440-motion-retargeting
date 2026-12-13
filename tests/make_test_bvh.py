"""
Generate a minimal valid BVH file with a Mixamo-like skeleton for testing the
bpy BVH import path. This is a test fixture only - real Mixamo BVH files should
be used for the actual experiments.

Run with the framework .venv (writes a BVH that bpy can import).
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "motions", "mixamo", "walk_test.bvh")

HIERARCHY = """ROOT mixamorig:Hips
{
  OFFSET 0.00 0.90 0.00
  CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation
  JOINT mixamorig:LeftUpLeg
  {
    OFFSET 0.05 0.00 0.00
    CHANNELS 3 Zrotation Xrotation Yrotation
    JOINT mixamorig:LeftLeg
    {
      OFFSET 0.00 -0.42 0.00
      CHANNELS 3 Zrotation Xrotation Yrotation
      JOINT mixamorig:LeftFoot
      {
        OFFSET 0.00 -0.40 0.00
        CHANNELS 3 Zrotation Xrotation Yrotation
        End Site
        {
          OFFSET 0.00 -0.05 0.00
        }
      }
    }
  }
  JOINT mixamorig:RightUpLeg
  {
    OFFSET -0.05 0.00 0.00
    CHANNELS 3 Zrotation Xrotation Yrotation
    JOINT mixamorig:RightLeg
    {
      OFFSET 0.00 -0.42 0.00
      CHANNELS 3 Zrotation Xrotation Yrotation
      JOINT mixamorig:RightFoot
      {
        OFFSET 0.00 -0.40 0.00
        CHANNELS 3 Zrotation Xrotation Yrotation
        End Site
        {
          OFFSET 0.00 -0.05 0.00
        }
      }
    }
  }
  JOINT mixamorig:Spine
  {
    OFFSET 0.00 0.10 0.00
    CHANNELS 3 Zrotation Xrotation Yrotation
    JOINT mixamorig:Spine1
    {
      OFFSET 0.00 0.12 0.00
      CHANNELS 3 Zrotation Xrotation Yrotation
      JOINT mixamorig:Spine2
      {
        OFFSET 0.00 0.12 0.00
        CHANNELS 3 Zrotation Xrotation Yrotation
        JOINT mixamorig:Neck
        {
          OFFSET 0.00 0.08 0.00
          CHANNELS 3 Zrotation Xrotation Yrotation
          JOINT mixamorig:Head
          {
            OFFSET 0.00 0.12 0.00
            CHANNELS 3 Zrotation Xrotation Yrotation
            End Site
          {
            OFFSET 0.00 0.15 0.00
          }
          }
        }
      }
    }
  }
}
"""

def main():
    import math
    frames = []
    # Channel order follows hierarchy depth-first:
    # Hips(6): Xpos Ypos Zpos Zrot Xrot Yrot
    # then 11 joints x 3 rot (Zrot Xrot Yrot):
    # LeftUpLeg, LeftLeg, LeftFoot, RightUpLeg, RightLeg, RightFoot,
    # Spine, Spine1, Spine2, Neck, Head  => total 6 + 11*3 = 39
    for i in range(30):
        s = math.sin(2 * math.pi * i / 30) * 20
        vals = (
            [0.0, 0.90, 0.0, 0, 0, 0]           # Hips (6)
            + [s, 0, 0] + [0, 0, 0] + [-s, 0, 0] # LeftUpLeg, LeftLeg, LeftFoot (9)
            + [0, 0, 0] + [0, 0, 0] + [0, 0, 0]  # RightUpLeg, RightLeg, RightFoot (9)
            + [0, 0, 0] + [0, 0, 0] + [0, 0, 0]  # Spine, Spine1, Spine2 (9)
            + [0, 0, 0] + [0, 0, 0]              # Neck, Head (6)
        )
        assert len(vals) == 39, len(vals)
        frames.append(" ".join(f"{v:.5f}" for v in vals))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        f.write("HIERARCHY\n" + HIERARCHY)
        f.write(f"MOTION\nFrames: {len(frames)}\nFrame Time: 0.033333\n")
        f.write("\n".join(frames) + "\n")
    print("wrote", OUT)


if __name__ == "__main__":
    main()

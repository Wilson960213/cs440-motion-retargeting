"""Build the offline viewer from measured traces, without a network or JS framework."""
import csv
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
folder = ROOT/"results/defense/extension"


def scalar(value):
    try:
        return round(float(value),7)
    except ValueError:
        return value


def load(name):
    with (folder/(name+".csv")).open(encoding="utf8") as fp:
        reader = csv.DictReader(fp)
        return dict(keys=reader.fieldnames, values=[[scalar(t) for t in r.values()] for r in reader])


def build():
    data = {n: load(n) for n in ("legs","release","phases","phase_counts","rescore","arms","arms_pose","arm_frames")}
    template = Path(__file__).with_name("lab.html").read_text(encoding="utf8")
    payload = json.dumps(data, separators=(",",":"), allow_nan=False).replace("<",r"\u003c")
    (folder/"CS440_Lab.html").write_text(template.replace("@@DATA@@",payload),encoding="utf8",newline="\n")


if __name__=="__main__":
    build()

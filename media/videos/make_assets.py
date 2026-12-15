"""Regenerate the data the README videos are drawn from, using solo.skills itself.

    python media/videos/make_assets.py
    cd media/videos/skills-demo && npx hyperframes render -o ../../demos/solo-skills-demo.mp4

The SO-101 motion in both videos is the real output of `so101_execute_plan`: the same plan,
objects and digest as `solo skills plan` prints. Nothing is keyframed by hand.
"""

import json
import math
import pathlib
import shutil
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))

from solo.skills import invoke  # noqa: E402
from solo.skills.library.kinematics import SO101  # noqa: E402

OBJECTS = {"red_cube": [0.2, 0.05, 0.0125], "blue_cube": [0.24, -0.02, 0.0125], "bowl": [0.18, -0.08, 0.0]}
PLAN = "move_above(red_cube)\ngrasp(red_cube)\nlift()\nmove_above(bowl)\nrelease(bowl)\ngo_home()"


def link_points(q):
    """Base, shoulder, elbow, wrist and tip positions for joint angles q (same model as the skills)."""
    pan, a1 = q[0], q[1]
    a2, a3 = a1 + q[2], a1 + q[2] + q[3]
    r = [0.0, 0.0, SO101["l1"] * math.cos(a1)]
    h = [0.0, SO101["h0"], SO101["h0"] + SO101["l1"] * math.sin(a1)]
    r.append(r[-1] + SO101["l2"] * math.cos(a2))
    h.append(h[-1] + SO101["l2"] * math.sin(a2))
    r.append(r[-1] + SO101["l3"] * math.cos(a3))
    h.append(h[-1] + SO101["l3"] * math.sin(a3))
    return [[round(rr * math.cos(pan), 5), round(rr * math.sin(pan), 5), round(hh, 5)] for rr, hh in zip(r, h)]


def main():
    env = invoke("so101_execute_plan", {"objects": OBJECTS, "plan": PLAN, "hz": 30})
    assert env["ok"] and env["result"]["completed"], env
    res = env["result"]
    home = invoke("so101_inverse_kinematics", {"tip": [0.14, 0.0, 0.17]})["result"]["joints"]
    frames = [{"t": 0, "q": home, "g": 0.046, "label": "start", "p": link_points(home)}]
    for w in res["waypoints"]:
        frames.append({"t": w["t"], "q": [round(x, 5) for x in w["joints"]], "g": w["gripper"], "label": w["label"],
                       "p": link_points(w["joints"]), "tip": [round(x, 4) for x in w["tip"]]})
    data = {"plan": PLAN.split("\n"), "objects": OBJECTS, "final": res["objects"], "duration": res["duration"],
            "frames": frames, "digest": env["digest"], "joint_names": res["joint_names"],
            "steps": [{"skill": s["skill"], "object": s["object"], "from": s["waypoints"][0], "to": s["waypoints"][1]}
                      for s in res["steps"]]}
    js = "window.SO101_PLAN = " + json.dumps(data, separators=(",", ":")) + ";\n"
    for project in ("skills-demo", "walkthrough"):
        assets = HERE / project / "assets"
        assets.mkdir(exist_ok=True)
        (assets / "so101_plan.js").write_text(js, encoding="utf-8", newline="\n")
        shutil.copy(HERE / "shared" / "arm.js", assets / "arm.js")
    print(f"{len(frames) - 1} waypoints, {res['duration']:.2f} s, digest {env['digest'][:12]}")


if __name__ == "__main__":
    main()

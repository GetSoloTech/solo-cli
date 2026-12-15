"""Regenerate the data the README videos are drawn from, using solo.skills and the solo CLI itself.

    python media/videos/make_assets.py
    cd media/videos/skills-demo && npx hyperframes render -o ../../demos/solo-skills-demo.mp4

The SO-101 motion in every video is the real output of `so101_execute_plan`: the same plan,
objects and digest as `solo skills plan` prints. Nothing is keyframed by hand. The terminal text in
workshops-demo and hub-tour is captured from real `solo` runs (with solo-router installed, if present).
"""

import ast
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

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


def plan_data(objects, plan):
    env = invoke("so101_execute_plan", {"objects": objects, "plan": plan, "hz": 30})
    assert env["ok"] and env["result"]["completed"], env
    res = env["result"]
    home = invoke("so101_inverse_kinematics", {"tip": [0.14, 0.0, 0.17]})["result"]["joints"]
    frames = [{"t": 0, "q": home, "g": 0.046, "label": "start", "p": link_points(home)}]
    for w in res["waypoints"]:
        frames.append({"t": w["t"], "q": [round(x, 5) for x in w["joints"]], "g": w["gripper"], "label": w["label"],
                       "p": link_points(w["joints"]), "tip": [round(x, 4) for x in w["tip"]]})
    return {"plan": plan.split("\n"), "objects": objects, "final": res["objects"], "duration": res["duration"],
            "frames": frames, "digest": env["digest"], "joint_names": res["joint_names"],
            "steps": [{"skill": s["skill"], "object": s["object"], "from": s["waypoints"][0], "to": s["waypoints"][1]}
                      for s in res["steps"]]}


def workshop_plan():
    """OBJECTS and PLAN exactly as the skills-and-router workshop's step-4 script defines them."""
    script = HERE.parents[1] / "solo/workshops/skills-and-router/scripts/04_route_and_execute.py"
    values = {}
    for node in ast.parse(script.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("OBJECTS", "PLAN"):
            values[node.targets[0].id] = ast.literal_eval(node.value)
    return values["OBJECTS"], values["PLAN"]


def solo(*args, columns=78, cwd=None):  # 78 columns fill the films' terminal window at a legible size
    """Run the CLI in this checkout, plain text, as a user would see it."""
    env = {**os.environ, "COLUMNS": str(columns), "NO_COLOR": "1", "TERM": "dumb", "PYTHONPATH": str(HERE.parents[1])}
    out = subprocess.run([sys.executable, "-m", "solo.cli", *args], capture_output=True, text=True, env=env, timeout=600,
                         cwd=cwd)
    return out.stdout.rstrip("\n").split("\n")


def write_js(project, name, var, data):
    assets = HERE / project / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    (assets / name).write_text(f"window.{var} = " + json.dumps(data, separators=(",", ":")) + ";\n", encoding="utf-8",
                               newline="\n")
    if var == "SO101_PLAN":
        shutil.copy(HERE / "shared" / "arm.js", assets / "arm.js")


def main():
    data = plan_data(OBJECTS, PLAN)
    for project in ("skills-demo", "walkthrough"):
        write_js(project, "so101_plan.js", "SO101_PLAN", data)
    print(f"{len(data['frames']) - 1} waypoints, {data['duration']:.2f} s, digest {data['digest'][:12]}")

    objects, plan = workshop_plan()
    ws = plan_data(objects, plan)
    write_js("workshops-demo", "so101_plan.js", "SO101_PLAN", ws)
    run = solo("workshops", "run", "skills-and-router", "-y", "--offline")
    write_js("workshops-demo", "terminal.js", "TERMINAL", {
        "list": solo("workshops", "list", "--offline"),
        "run": run,
        "router": shutil.which("solo-router") is not None,
    })
    with tempfile.TemporaryDirectory() as tmp:
        got = solo("workshops", "get", "so101-first-arm", "--offline", cwd=tmp)
        scripts = sorted(p.name for p in (pathlib.Path(tmp) / "so101-first-arm" / "scripts").iterdir())
    write_js("hub-tour", "terminal.js", "TERMINAL", {
        "get": got,
        "scripts": scripts,
        "robots": solo("robots", "show", "so101", "--offline"),
        "workshops": solo("workshops", "list", "--robot", "so101", "--offline"),
        "serve": solo("serve", "-s", "ollama", "-m", "llama3.2"),
    })
    print(f"workshop plan: {len(ws['frames']) - 1} waypoints, digest {ws['digest'][:12]}; run: {len(run)} lines")


if __name__ == "__main__":
    main()

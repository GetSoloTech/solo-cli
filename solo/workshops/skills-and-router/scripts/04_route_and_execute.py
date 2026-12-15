#!/usr/bin/env python3
"""Route an instruction with solo-router, then execute the plan deterministically with solo skills.

Part of the Solo workshop "skills-and-router". Run it with `solo workshops run skills-and-router --step 4`.
"""
import json
import shutil
import subprocess

from solo.skills.server import run_plan

INSTRUCTION = "pick up the red cube and put it in the bowl"
OBJECTS = {"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.15, -0.12, 0.03]}
# What a planner model returns for INSTRUCTION. With an LLM key, solo-router's planner writes this text.
PLAN = "move_above(red_cube)\ngrasp(red_cube)\nlift()\nmove_above(bowl)\nrelease(bowl)"

# Three instructions, three different routes. `--providers ''` means "no cloud keys", so planning stays on the robot.
ROUTES = [
    ["plan how to clear the table, then put the cube in the bowl", "--providers", ""],
    [INSTRUCTION, "-e", "so101", "-o", "rgb,proprio", "--hz", "30"],
    ["stop!"],
]

if shutil.which("solo-router"):
    for args in ROUTES:
        print("$ solo-router route " + " ".join(repr(a) if " " in a or not a else a for a in args))
        subprocess.run(["solo-router", "route", *args], check=False)
        print()
else:
    print("solo-router is not installed (pip install solo-router); using the canned plan.\n")

out = run_plan({"plan": PLAN, "objects": OBJECTS})
result = out["envelope"]["result"]
print(f"ok={out['ok']}  calls={out['calls']}  digest={out['envelope'].get('digest', '')[:16]}")
for wp in result["waypoints"]:
    print(f"  t={wp['t']:.2f}s  {wp['label']:<22} joints={[round(j, 3) for j in wp['joints']]}")
print("final objects:", json.dumps(result["objects"]))

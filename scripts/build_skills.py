"""Generate the Agent Skills folders (skills/<name>/SKILL.md, REFERENCE.md, scripts/run.py) from the registry.

The layout follows https://github.com/anthropics/skills and the Agent Skills spec
(https://agentskills.io/specification): one folder per skill, a SKILL.md with `name` and
`description` frontmatter, and helper scripts the agent runs as black boxes.

    python scripts/build_skills.py          # write
    python scripts/build_skills.py --check  # fail if the committed files are stale (CI)
"""

from __future__ import annotations

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from solo.skills import REGISTRY, invoke  # noqa: E402

# One Agent Skill per domain. `functions` lists the deterministic functions it exposes.
PACKS = {
    "so101-pick-and-place": {
        "title": "SO-101 Pick and Place",
        "category": "so101",
        "description": "Execute pick-and-place plans on an SO-101 (or SO-100) robot arm deterministically: "
                       "move_above, grasp, lift, release and go_home turn known object positions into closed-form IK "
                       "joint waypoints and an updated world state. Use when a planner (an LLM via solo-router, or "
                       "you) has produced skill calls such as 'move_above(red_cube)' and they must become an exact, "
                       "replayable joint trajectory.",
        "guide": """\
1. Get object positions in the arm base frame (meters, z up), e.g. from `bbox_ground_point`
   in the camera-geometry skill. Never invent positions.
2. Write the plan as one call per line, using only these skills:
   `move_above(obj)`, `grasp(obj)`, `lift()`, `release(obj_or_container)`, `go_home()`.
3. Run the whole plan with `so101_execute_plan`, passing `objects` and the plan text.
4. Read `completed`. If it is false, the arm holds position: report `steps[failed_step].error`
   (`unknown_object`, `unreachable`, `joint_limit`, `grasp_missed`, ...) and re-plan. Do not retry blindly.
5. Send `action.points` to the arm, and keep the returned `state` and `objects` for the next call.

Canonical plan for "put the red cube in the bowl":

```
move_above(red_cube)
grasp(red_cube)
lift()
move_above(bowl)
release(bowl)
go_home()
```

Containers (bowl, bin, box, basket, tray, cup, plate, or the `containers` list) cannot be grasped;
releasing over one drops the held object inside. Set `hz` to get dense min-jerk waypoints instead of
key poses, and lower `max_speed` (or pass solo-router's `guardrails.max_speed_mps`) near people.""",
    },
    "robot-kinematics": {
        "title": "Robot Kinematics",
        "category": "kinematics",
        "description": "Closed-form forward and inverse kinematics: Denavit-Hartenberg forward kinematics for any "
                       "serial arm, analytic planar two-link IK, and SO-101 FK/IK with joint-limit checks. Use when "
                       "you need joint angles for a Cartesian target or the pose for given joint angles, and an "
                       "explicit 'unreachable' instead of a guess.",
        "guide": """\
- `so101_inverse_kinematics` takes a gripper tip `[x, y, z]` (m, base frame, z up) and returns 5 joint
  angles. It fails with `unreachable` or `joint_limit` rather than clamping. Check `fk_error_m`.
- `so101_forward_kinematics` is the inverse check; it also lists any `limit_violations`.
- `dh_forward_kinematics` works for any arm given standard DH rows `{a, alpha, d, theta_offset, type}`.
- `planar_2link_ik` returns both elbow solutions so you can choose; it never picks silently.
- Joint limits are in the model's zero convention (all links horizontal). Map them to your servo
  calibration before driving hardware.""",
    },
    "motion-trajectories": {
        "title": "Motion Trajectories",
        "category": "motion",
        "description": "Time-parameterized motion: trapezoidal velocity profiles, synchronized multi-joint "
                       "trajectories, minimum-jerk trajectories and straight-line Cartesian paths, all sampled on "
                       "a fixed time grid. Use when a target must become a smooth, limit-respecting trajectory a "
                       "controller can follow.",
        "guide": """\
- `joint_trajectory`: start/goal joint vectors with per-joint (or shared) `v_max` and `a_max`; all joints
  start and stop together, timed by `limiting_joint`.
- `trapezoidal_profile`: one axis; omit `hz` for timing only.
- `min_jerk_trajectory`: fixed duration, any dimension; smoothest for position-controlled servos.
- `cartesian_path`: densify sparse 3D waypoints at `step` spacing, then IK each point.
- Every trajectory is capped at 20000 samples and fails with `too_many_samples` instead of truncating.""",
    },
    "grasp-synthesis": {
        "title": "Grasp Synthesis",
        "category": "grasp",
        "description": "Analytic parallel-jaw grasp and place poses for boxes and cylinders on a surface: jaw "
                       "direction, opening width, pre-grasp, grasp, lift, approach, release and retreat points. Use "
                       "after perception gives an object's centre and size, before motion planning.",
        "guide": """\
- `top_down_grasp` closes across the object's narrower side and fails with `too_wide` if the gripper
  cannot open enough. Feed `pregrasp`, `grasp`, `lift` to the kinematics skill in that order.
- `place_pose` gives the approach, release and retreat points for setting an object on a surface
  or into a container.
- Defaults match the SO-101 gripper (46 mm max opening). Pass `max_opening` for other grippers.""",
    },
    "grid-navigation": {
        "title": "Grid Navigation",
        "category": "navigation",
        "description": "Deterministic path planning on 2D occupancy grids: obstacle inflation for a robot radius "
                       "and A* with fixed tie-breaking, returning cell and world-coordinate paths. Use for mobile "
                       "robots, quadrupeds and humanoids moving through a mapped space.",
        "guide": """\
1. Encode the map as strings, top row first: `.` free, anything else occupied.
2. Run `inflate_obstacles` with the robot radius in cells, then plan on the inflated grid.
3. Call `astar_grid` with `start` and `goal` as `[row, col]`; add `resolution` and `origin` for
   `path_world` in meters. Expect `no_path`, `blocked` or `budget_exceeded` as structured errors.
4. Track the path with `pure_pursuit` from the mobile-base-control skill.

Equal-cost alternatives are broken by (f, h, row, col), so a map always yields the same path.""",
    },
    "mobile-base-control": {
        "title": "Mobile Base Control",
        "category": "control",
        "description": "Feedback control and wheeled-base kinematics: a stateless PID step, differential-drive "
                       "wheel speeds and odometry, and pure-pursuit path tracking. Use to turn a path or setpoint "
                       "into velocity commands on AMRs, LeKiwi-style mobile manipulators or any wheeled base.",
        "guide": """\
- `pid_step` keeps no memory: pass the returned `state` into the next call. It includes anti-windup
  and output clamping.
- `diff_drive_wheel_speeds` scales both wheels together when a wheel limit is hit, preserving the
  curvature of the commanded arc.
- `diff_drive_odometry` integrates encoder increments with the exact arc model.
- `pure_pursuit` returns `(v, omega)` towards a lookahead point and `reached: true` at the goal.""",
    },
    "camera-geometry": {
        "title": "Camera Geometry",
        "category": "geometry",
        "description": "Frames, rotations and pinhole cameras: Euler/quaternion conversion, pose composition and "
                       "inversion, point transforms, pixel deprojection and projection, and ray-casting a "
                       "detection box onto the table to get an object's 3D position. Use to connect perception "
                       "output (pixels, boxes) to robot coordinates.",
        "guide": """\
- Quaternions are `[x, y, z, w]`; poses are `{position, quaternion}` meaning `parent_T_child`.
- `bbox_ground_point` turns a detector box (e.g. Florence-2 output) plus camera intrinsics and
  `world_T_camera` into the object's position on a plane. This is how the SO-101 demo grounds objects.
- `deproject_pixel` uses a measured depth; `project_point` checks whether a point is in view.
- Camera axes are x right, y down, z forward.""",
    },
    "robot-safety": {
        "title": "Robot Safety",
        "category": "safety",
        "description": "Safety checks that never move the robot: emergency stop and hold, workspace bounds, "
                       "sphere-based collision clearance, and enforcing solo-router guardrails (speed and force "
                       "caps). Use before executing any motion and whenever a stop is requested.",
        "guide": """\
- A stop request always wins: call `emergency_stop`; it cannot fail.
- Before executing a trajectory, run `workspace_check` on its tip positions and
  `sphere_collision_check` on robot spheres against known obstacles. Execute only if both return `ok`.
- `apply_guardrails` takes solo-router's `guardrails` object (`max_speed_mps`, `max_force_n`) and
  scales commands down, reporting what was `limited`.""",
    },
}

CONTRACT = """\
## The determinism contract

Every function here is 100% deterministic:

- Same arguments, same result, byte for byte, on any machine. No clock, randomness, files, network or
  hidden state. Learned models are not used.
- Arguments are validated against a JSON schema; bad input returns `invalid_args`, never a guess.
- Numbers are rounded to 9 decimals; every loop has a hard cap.
- Every call returns an envelope `{skill, version, ok, result | error, digest}`. The `digest` is a SHA-256
  of the canonical request and result, so two runs can be compared exactly."""

HOW_TO_CALL = """\
## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py {fn} '{args}'
python scripts/run.py --list        # functions in this skill
python scripts/run.py --help
```

It needs the `solo.skills` module from [solo-cli](https://github.com/GetSoloTech/solo-cli): run it from a
solo-cli checkout (no install needed; standard library only, Python 3.9+) or after `pip install solo-cli`.
The same functions are also available as:

- `solo skills call <function> '<json>'` on the command line;
- an HTTP server, `solo skills serve` (`POST /v1/skills/<name>`), which solo-router uses as an action backend;
- OpenAI-compatible tool definitions, `solo skills tools`, for LLM function calling.

If a call returns `ok: false`, report `error.code` and `error.message`; do not retry with invented values."""

RUN_PY = '''\
#!/usr/bin/env python3
"""Run a Solo skills function: python scripts/run.py <function> '<json args>'  (or '-' to read stdin).

Generated by scripts/build_skills.py. Prints the result envelope as JSON; exits 1 if ok is false.
"""

import json
import pathlib
import sys

FUNCTIONS = {functions}

try:
    import solo.skills as solo_skills
except ImportError:  # running from a solo-cli checkout
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))
    try:
        import solo.skills as solo_skills
    except ImportError:
        sys.exit("solo.skills not found: run from a solo-cli checkout or pip install solo-cli")


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__.strip())
        print("\\nfunctions: " + ", ".join(FUNCTIONS))
        return 0
    if argv[0] == "--list":
        for name in FUNCTIONS:
            print(name + ": " + solo_skills.REGISTRY[name].description)
        return 0
    name = argv[0]
    if name not in FUNCTIONS:
        print("not in this skill: " + name + " (functions: " + ", ".join(FUNCTIONS) + ")", file=sys.stderr)
        return 2
    raw = argv[1] if len(argv) > 1 else "{{}}"
    args = json.loads(sys.stdin.read() if raw == "-" else raw)
    env = solo_skills.invoke(name, args)
    print(json.dumps(env, indent=2, sort_keys=True))
    return 0 if env["ok"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
'''


def functions(category):
    return [n for n in sorted(REGISTRY) if REGISTRY[n].category == category]


def short(text, n=110):
    first = text.replace("e.g.", "e\0g\0").split(". ")[0].rstrip(".").replace("e\0g\0", "e.g.")
    return first if len(first) <= n else first[: n - 1] + "…"


def skill_md(pack, meta):
    fns = functions(meta["category"])
    ex = next((REGISTRY[f].examples[0] for f in fns if REGISTRY[f].examples), {})
    ex_fn = next((f for f in fns if REGISTRY[f].examples), fns[0])
    rows = "\n".join(f"| `{f}` | {short(REGISTRY[f].description)} |" for f in fns)
    emb = sorted({e for f in fns for e in REGISTRY[f].embodiments})
    return f"""---
name: {pack}
description: {meta["description"]}
license: Apache-2.0. Complete terms in LICENSE.txt
---

# {meta["title"]}

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: {", ".join(emb)}.

| Function | What it does |
| --- | --- |
{rows}

## How to use it

{meta["guide"]}

{HOW_TO_CALL.format(fn=ex_fn, args=json.dumps(ex, separators=(", ", ": ")))}

{CONTRACT}
"""


def reference_md(pack, meta):
    out = [f"# {pack} reference\n", "Generated from the solo-skills registry. Schemas are JSON Schema; "
           "every function returns the envelope `{skill, version, ok, result | error, digest}`.\n"]
    for f in functions(meta["category"]):
        spec = REGISTRY[f]
        out.append(f"## `{f}` (v{spec.version})\n\n{spec.description}\n")
        out.append("Parameters:\n\n```json\n" + json.dumps(spec.params, indent=2) + "\n```\n")
        for ex in spec.examples:
            env = invoke(f, ex)
            result = json.dumps(env.get("result", env.get("error")), indent=2)
            if len(result) > 1500:
                result = result[:1500] + "\n  ... (truncated)"
            out.append("Example:\n\n```bash\npython scripts/run.py " + f + " '" + json.dumps(ex) + "'\n```\n\n"
                       "Result (digest `" + env["digest"][:16] + "…`):\n\n```json\n" + result + "\n```\n")
    return "\n".join(out)


def marketplace():
    return json.dumps({
        "name": "solo-cli",
        "owner": {"name": "Solo Tech", "url": "https://github.com/GetSoloTech"},
        "metadata": {"description": "100% deterministic physical AI skills for robots", "version": "0.1.0"},
        "plugins": [{
            "name": "physical-ai-skills",
            "description": "Deterministic robot skills: SO-101 pick and place, kinematics, trajectories, grasps, "
                           "grid navigation, mobile-base control, camera geometry and safety checks",
            "source": "./", "strict": False,
            "skills": [f"./skills/{p}" for p in PACKS],
        }],
    }, indent=2) + "\n"


def outputs():
    files = {}
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8").replace("\r\n", "\n")
    covered = set()
    for pack, meta in PACKS.items():
        fns = functions(meta["category"])
        covered.update(fns)
        base = f"skills/{pack}/"
        files[base + "SKILL.md"] = skill_md(pack, meta)
        files[base + "REFERENCE.md"] = reference_md(pack, meta)
        files[base + "scripts/run.py"] = RUN_PY.format(functions=json.dumps(fns))
        files[base + "LICENSE.txt"] = license_text
    missing = set(REGISTRY) - covered
    if missing:
        raise SystemExit(f"skills not in any pack: {sorted(missing)}")
    files[".claude-plugin/marketplace.json"] = marketplace()
    return files


def main():
    check = "--check" in sys.argv
    stale = []
    for rel, text in outputs().items():
        path = ROOT / rel
        if check:
            # Compare as UTF-8 with LF newlines: Windows checkouts may convert to CRLF.
            if not path.exists() or path.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
                stale.append(rel)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
        if rel.endswith("run.py"):
            path.chmod(0o755)
    if check and stale:
        raise SystemExit("stale generated files (run python scripts/build_skills.py): " + ", ".join(stale))
    print("up to date" if check else f"wrote {len(outputs())} files")


if __name__ == "__main__":
    main()

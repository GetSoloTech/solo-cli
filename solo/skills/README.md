# Solo Skills

**Same input. Same motion. Every time.**

`solo skills` is a library of 100% deterministic physical AI skills, callable by an LLM router such as
[solo-router](https://github.com/ddiddi/solo-router). The code lives in `solo/skills/` and uses only the
Python standard library, so it runs on the robot.

```bash
solo skills plan "move_above(red_cube)
grasp(red_cube)
lift()
move_above(bowl)
release(bowl)
go_home()" --objects '{"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.18, -0.08, 0.0]}'
# -> joint trajectory for an SO-101, the cube's new position (in the bowl), and a SHA-256 digest
```

## Why

An LLM is good at deciding *what* to do: "grasp the red cube, then put it in the bowl". It should not be
the thing that decides *how many radians* the elbow turns. Learned policies are good at contact-rich
dexterity, but they are stochastic, hard to audit and expensive to run.

A large part of robotics is neither. Inverse kinematics, trajectory timing, grasp geometry, path planning,
odometry, workspace and collision checks, and the stop button all have exact answers. Solo skills package
those answers as **skills**: small, pure functions with a JSON schema, that an LLM (or a router in front
of several LLMs and policies) can call by name.

```
 "put the red cube in the bowl"
        │
        ▼
 ┌──────────────┐  routes the instruction: planner LLM, VLA, or a deterministic skill
 │  solo-router │
 └──────┬───────┘
        │  planner writes skill calls:  move_above(red_cube) · grasp(red_cube) · lift() · ...
        ▼
 ┌──────────────┐  closed-form IK · min-jerk timing · grasp geometry · guardrails
 │  solo skills │  same input → same output, byte for byte, with a digest
 └──────┬───────┘
        ▼
 joint trajectory · new world state · or an explicit hold with the reason
```

- **Deterministic**: no randomness, no clock, no network, no hidden state, no learned weights.
- **Auditable**: every call returns a SHA-256 digest of the canonical request and result.
- **Fail-closed**: out of reach, past a joint limit, unknown object, grasp missed → a structured error and a
  `hold`, never a guess.
- **Tiny**: Python 3.10+ and the standard library. Runs on the robot.
- **Three ways in**: HTTP backend for solo-router, OpenAI-compatible tools for any LLM, and
  [Agent Skills](https://github.com/anthropics/skills) folders for Claude and other agents.

## Quick start

```bash
solo skills list                                   # 34 skills, by category
solo skills show so101_inverse_kinematics          # schema + examples
solo skills call so101_inverse_kinematics '{"tip": [0.2, 0.0, 0.05]}'
solo skills call astar_grid '{"grid": ["....", ".##.", "...."], "start": [0, 0], "goal": [2, 3]}'
solo skills tools -c so101                         # OpenAI tools array for function calling
solo skills verify                                 # run every example twice and print digests
solo skills serve                                  # HTTP on :8300
```

From Python:

```python
from solo.skills import invoke

env = invoke("so101_inverse_kinematics", {"tip": [0.2, 0.0, 0.05]})
env["ok"], env["result"]["joints"], env["digest"]
```

## Skills

| Category | Skills |
| --- | --- |
| **SO-101 pick and place** | `move_above`, `grasp`, `lift`, `release`, `go_home`, `so101_execute_plan` |
| **Kinematics** | `so101_inverse_kinematics`, `so101_forward_kinematics`, `dh_forward_kinematics`, `planar_2link_ik` |
| **Motion** | `joint_trajectory`, `trapezoidal_profile`, `min_jerk_trajectory`, `cartesian_path` |
| **Grasp** | `top_down_grasp`, `place_pose` |
| **Navigation** | `astar_grid`, `inflate_obstacles` |
| **Control** | `pid_step`, `pure_pursuit`, `diff_drive_wheel_speeds`, `diff_drive_odometry` |
| **Geometry** | `bbox_ground_point`, `deproject_pixel`, `project_point`, `compose_poses`, `invert_pose`, `transform_points`, `euler_to_quat`, `quat_to_euler` |
| **Safety** | `emergency_stop`, `workspace_check`, `sphere_collision_check`, `apply_guardrails` |

The SO-101 skills are the ones the [solo-router SO-101 demo](https://ddiddi.github.io/solo-router/demo.html)
asks its planner for (`move_above(obj)`, `grasp(obj)`, `lift()`, `release(obj)`, `go_home()`), with the
same arm geometry. Here they run as closed-form IK on an explicit world state:

```json
{"objects": {"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.18, -0.08, 0.0]},
 "state":   {"tip": [0.14, 0.0, 0.17], "gripper": 0.046, "holding": null}}
```

Each call returns the next `state` and `objects`, so a plan can run in one call
(`so101_execute_plan`) or one skill at a time with the state passed along. Set `hz` for dense min-jerk
waypoints instead of key poses.

SO-101 geometry and joint limits are approximate and use the model's zero convention (every link
horizontal). Measure your arm and map the angles to your servo calibration before driving hardware.

## With solo-router

solo-router decides which model handles an instruction. Solo skills plug in as one more backend: an
onboard, ~1 ms, never-learned action model.

```bash
pip install git+https://github.com/ddiddi/solo-router pyyaml   # alongside solo-cli

# 1. Merge the skills intent, model and decision into a router config.
solo skills router-config --merge "$(python -c 'import solo_router, os; print(os.path.join(os.path.dirname(solo_router.__file__), "router.yaml"))')" > fleet.yaml

# 2. Run both.
solo skills serve &                       # :8300
solo-router -c fleet.yaml serve --proxy & # :8899

# 3. Route and act.
solo-router -c fleet.yaml route "move_above(red_cube)
grasp(red_cube)
lift()
move_above(bowl)
release(bowl)
go_home()" -e so101
# deterministic_skills -> solo-skills @ onboard (~1ms)

curl -s localhost:8899/v1/actions -d @tutorials/skills/put_red_cube_in_bowl.json
# {"route": {"decision": "deterministic_skills", "model": "solo-skills", ...},
#  "action": {"type": "joint_trajectory", "points": [...], "solo_skills": {"completed": true, "digest": "..."}}}
```

The overlay ([`router.yaml`](router.yaml)) adds:

| Piece | What it does |
| --- | --- |
| `signals.intent.skill` | Instructions that name skills get intent `skill`. It is appended last, so ties still go to learned policies: "pick up the red cup" stays on the VLA. |
| `models: solo-skills` | Onboard, `safety_tier: 3`, `base_url: http://127.0.0.1:8300`. solo-router forwards `/v1/actions` to its `/act`. |
| `decisions: deterministic_skills` | Priority 310: above `realtime_manipulation`, below `emergency_stop`. |

Short plans can tie: `move_above(red_cube)` plus `grasp(red_cube)` scores 2 for `skill` and 2 for
`manipulation` (grasp, cube), and ties go to the learned policy. When a client already holds exact skill
calls, send `"overrides": {"intent": "skill"}` in the robot request to force the deterministic route. Stop still preempts everything, and solo-router's `guardrails.max_speed_mps` caps the
tip speed of every SO-101 trajectory.

**solo-router v0.1 note**: it forwards `/v1/actions` only to models of kind `vla` or `nav`, so the
overlay registers solo-skills as `kind: vla`. It is not a learned model.

### LLM function calling

`GET /v1/tools` returns the skills as an OpenAI `tools` array. Give it to any planner, then send the
model's `tool_calls` to `POST /v1/tool_calls`; you get back the `role: tool` messages to append.
[`tutorials/skills/llm_tool_loop.py`](../../tutorials/skills/llm_tool_loop.py) runs the loop through solo-router, and falls
back to parsing a plain-text plan for models that answer in text.

## As Agent Skills (Claude and other agents)

[`skills/`](../../skills/) follows the layout of [anthropics/skills](https://github.com/anthropics/skills) and
the [Agent Skills spec](https://agentskills.io/specification): one folder per domain with a `SKILL.md`
(`name` and `description` frontmatter, then instructions), a `REFERENCE.md` with every schema and a worked
example, and `scripts/run.py` to call the functions.

| Skill | Use it to |
| --- | --- |
| [`so101-pick-and-place`](../../skills/so101-pick-and-place/SKILL.md) | turn a skill-call plan into an SO-101 joint trajectory |
| [`robot-kinematics`](../../skills/robot-kinematics/SKILL.md) | solve FK/IK in closed form |
| [`motion-trajectories`](../../skills/motion-trajectories/SKILL.md) | time a move within velocity and acceleration limits |
| [`grasp-synthesis`](../../skills/grasp-synthesis/SKILL.md) | get pre-grasp, grasp, lift and place poses |
| [`grid-navigation`](../../skills/grid-navigation/SKILL.md) | plan paths on an occupancy grid |
| [`mobile-base-control`](../../skills/mobile-base-control/SKILL.md) | PID, differential drive, pure pursuit |
| [`camera-geometry`](../../skills/camera-geometry/SKILL.md) | go from pixels and boxes to robot coordinates |
| [`robot-safety`](../../skills/robot-safety/SKILL.md) | stop, and check workspace, collisions and guardrails |

In Claude Code, add this repo as a plugin marketplace:

```
/plugin marketplace add GetSoloTech/solo-cli
/plugin install physical-ai-skills@solo-cli
```

The folders are generated from the code (`python scripts/build_skills.py`), and CI fails if they drift.

## The determinism contract

Every skill is a pure function from a JSON object to a JSON object, and:

1. reads nothing but its arguments: no clock, random numbers, files, network, environment or state
   between calls;
2. validates its arguments against its JSON schema first (`invalid_args` otherwise);
3. runs in bounded time: every loop has a cap (`too_many_samples`, `budget_exceeded`);
4. rounds every number to 9 decimals, maps `-0.0` to `0.0` and rejects NaN and infinity, so results are
   identical across CPUs, operating systems and Python versions;
5. breaks every tie by a documented rule (A* by `(f, h, row, col)`, grasps by axis order);
6. fails with a deterministic `{code, message}` and never returns a "best guess".

`invoke()` wraps each call in an envelope:

```json
{"skill": "so101_inverse_kinematics", "version": "1.0.0", "ok": true,
 "result": {"joints": [0.0, 0.876147245, -1.248549434, -1.198394138, 0.0], "...": "..."},
 "digest": "78d1fba3..."}
```

The digest is a SHA-256 of the canonical (sorted-key, ASCII) JSON of the contract version, skill, version,
arguments with defaults filled in, and result. Log it next to every command a robot executes and you can
replay and prove any run.

How it is enforced:

- [`tests/skills/golden.json`](../../tests/skills/golden.json): digests for 45 cases covering every skill and the main error
  paths. CI checks them on Linux, macOS and Windows with Python 3.10, 3.12 and 3.13.
- The same digests must come out of fresh processes with different `PYTHONHASHSEED`s.
- A lint test parses every skill module and fails on imports of `random`, `time`, `datetime`, `uuid`,
  `os`, `socket`, `threading`, `numpy`, `torch` and friends, and on calls to `hash()`, `id()`, `open()`
  or `eval()`.

## HTTP API

`solo skills serve [--host 127.0.0.1] [--port 8300]`. Standard library only.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Liveness, skill count, contract version |
| `GET` | `/v1/skills`, `/v1/skills/<name>` | Skill cards: schema, category, embodiments, examples |
| `GET` | `/v1/tools` | OpenAI `tools` array (`?category=so101`, `?names=a,b`) |
| `POST` | `/v1/skills/<name>` | Body = arguments → envelope (`x-solo-skills-digest` header) |
| `POST` | `/v1/invoke` | `{"skill", "args"}` → envelope |
| `POST` | `/v1/plan` | Planner text → executed calls and an action |
| `POST` | `/v1/tool_calls` | OpenAI `tool_calls` → `role: tool` messages |
| `POST` | `/act` | solo-router policy contract: `{instruction, observation, guardrails}` → action |

`/act` behaviour, in order: a stop word or `observation.estop` returns `stop`; `observation.skill` with
`observation.args` calls that skill; otherwise the instruction is parsed as skill calls (SO-101 task skills
run as one plan with `observation.objects` and `observation.state`). Anything it cannot read exactly
returns `{"type": "hold", "hold_position": true, "reason": ...}`.

## Adding a skill

```python
from solo.skills.core import SkillError, skill
from solo.skills.mathx import num, obj


@skill("wrist_camera_fov", category="geometry",
       description="Horizontal field of view in radians from image width and focal length.",
       params=obj({"width": num("px", exclusiveMinimum=0), "fx": num("px", exclusiveMinimum=0)}, ["width", "fx"]),
       examples=({"width": 640, "fx": 600},))
def wrist_camera_fov(width, fx):
    import math
    return {"fov": 2 * math.atan(width / (2 * fx))}
```

Put it in `solo/skills/library/`, add a case to `tests/skills/cases.json`, run
`python scripts/update_skill_golden.py` and `python scripts/build_skills.py`, and `pytest tests/skills`. Changing a skill's output on purpose means bumping its
`version`; a golden digest that changes without one is a bug. See [`skills/_template/SKILL.md`](../../skills/_template/SKILL.md).

## Tests

```bash
PYTHONPATH=. pytest tests/skills    # pytest; pyyaml + solo-router enable the integration tests
```

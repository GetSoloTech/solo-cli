---
name: so101-pick-and-place
description: Execute pick-and-place plans on an SO-101 (or SO-100) robot arm deterministically: move_above, grasp, lift, release and go_home turn known object positions into closed-form IK joint waypoints and an updated world state. Use when a planner (an LLM via solo-router, or you) has produced skill calls such as 'move_above(red_cube)' and they must become an exact, replayable joint trajectory.
license: Apache-2.0. Complete terms in LICENSE.txt
---

# SO-101 Pick and Place

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: so100, so101.

| Function | What it does |
| --- | --- |
| `go_home` | Return the SO-101 gripper to its home pose |
| `grasp` | Descend onto an object, close the gripper and pick it up |
| `lift` | Raise the gripper straight up to carry height |
| `move_above` | Move the SO-101 gripper above an object (hover height, or carry height while holding) |
| `release` | Release the held object: over a container it drops inside, otherwise it is set down on the table |
| `so101_execute_plan` | Execute a whole SO-101 pick-and-place plan, given as planner text (one skill call per line, e.g. 'move_above(… |

## How to use it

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
key poses, and lower `max_speed` (or pass solo-router's `guardrails.max_speed_mps`) near people.

## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py so101_execute_plan '{"objects": {"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.18, -0.08, 0.0]}, "plan": "move_above(red_cube)\ngrasp(red_cube)\nlift()\nmove_above(bowl)\nrelease(bowl)\ngo_home()"}'
python scripts/run.py --list        # functions in this skill
python scripts/run.py --help
```

It needs the `solo.skills` module from [solo-cli](https://github.com/GetSoloTech/solo-cli): run it from a
solo-cli checkout (no install needed; standard library only, Python 3.9+) or after `pip install solo-cli`.
The same functions are also available as:

- `solo skills call <function> '<json>'` on the command line;
- an HTTP server, `solo skills serve` (`POST /v1/skills/<name>`), which solo-router uses as an action backend;
- OpenAI-compatible tool definitions, `solo skills tools`, for LLM function calling.

If a call returns `ok: false`, report `error.code` and `error.message`; do not retry with invented values.

## The determinism contract

Every function here is 100% deterministic:

- Same arguments, same result, byte for byte, on any machine. No clock, randomness, files, network or
  hidden state. Learned models are not used.
- Arguments are validated against a JSON schema; bad input returns `invalid_args`, never a guess.
- Numbers are rounded to 9 decimals; every loop has a hard cap.
- Every call returns an envelope `{skill, version, ok, result | error, digest}`. The `digest` is a SHA-256
  of the canonical request and result, so two runs can be compared exactly.

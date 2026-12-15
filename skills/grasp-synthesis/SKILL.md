---
name: grasp-synthesis
description: Analytic parallel-jaw grasp and place poses for boxes and cylinders on a surface: jaw direction, opening width, pre-grasp, grasp, lift, approach, release and retreat points. Use after perception gives an object's centre and size, before motion planning.
license: Apache-2.0. Complete terms in LICENSE.txt
---

# Grasp Synthesis

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: *.

| Function | What it does |
| --- | --- |
| `place_pose` | Where to release a held object so it rests on a surface or inside a container: the release point above the ta… |
| `top_down_grasp` | Top-down parallel-jaw grasp for a box or cylinder resting on a surface: chooses the jaw direction across the … |

## How to use it

- `top_down_grasp` closes across the object's narrower side and fails with `too_wide` if the gripper
  cannot open enough. Feed `pregrasp`, `grasp`, `lift` to the kinematics skill in that order.
- `place_pose` gives the approach, release and retreat points for setting an object on a surface
  or into a container.
- Defaults match the SO-101 gripper (46 mm max opening). Pass `max_opening` for other grippers.

## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py top_down_grasp '{"center": [0.2, 0.05, 0.0125], "size": [0.025, 0.025, 0.025]}'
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

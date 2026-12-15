---
name: motion-trajectories
description: Time-parameterized motion: trapezoidal velocity profiles, synchronized multi-joint trajectories, minimum-jerk trajectories and straight-line Cartesian paths, all sampled on a fixed time grid. Use when a target must become a smooth, limit-respecting trajectory a controller can follow.
license: Apache-2.0. Complete terms in LICENSE.txt
---

# Motion Trajectories

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: *.

| Function | What it does |
| --- | --- |
| `cartesian_path` | Straight-line waypoints between 3D points at a fixed spacing, with the time each segment takes at a speed lim… |
| `joint_trajectory` | Synchronized multi-joint trapezoidal trajectory from start to goal: every joint starts and stops together, ti… |
| `min_jerk_trajectory` | Minimum-jerk (quintic) rest-to-rest trajectory between two points of any dimension over a fixed duration |
| `trapezoidal_profile` | Rest-to-rest trapezoidal velocity profile for one axis |

## How to use it

- `joint_trajectory`: start/goal joint vectors with per-joint (or shared) `v_max` and `a_max`; all joints
  start and stop together, timed by `limiting_joint`.
- `trapezoidal_profile`: one axis; omit `hz` for timing only.
- `min_jerk_trajectory`: fixed duration, any dimension; smoothest for position-controlled servos.
- `cartesian_path`: densify sparse 3D waypoints at `step` spacing, then IK each point.
- Every trajectory is capped at 20000 samples and fails with `too_many_samples` instead of truncating.

## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py joint_trajectory '{"start": [0, 0], "goal": [1.0, -0.5], "v_max": [1.0], "a_max": [2.0], "hz": 10}'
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

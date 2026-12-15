---
name: mobile-base-control
description: Feedback control and wheeled-base kinematics: a stateless PID step, differential-drive wheel speeds and odometry, and pure-pursuit path tracking. Use to turn a path or setpoint into velocity commands on AMRs, LeKiwi-style mobile manipulators or any wheeled base.
license: Apache-2.0. Complete terms in LICENSE.txt
---

# Mobile Base Control

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: *, amr, humanoid, lekiwi, mobile_manipulator, quadruped.

| Function | What it does |
| --- | --- |
| `diff_drive_odometry` | Integrate wheel encoder increments into a new 2D pose using the exact arc model |
| `diff_drive_wheel_speeds` | Differential-drive inverse kinematics: body twist (v, omega) -> left/right wheel angular speeds |
| `pid_step` | One step of a PID controller (derivative on error) with integral anti-windup and output clamping |
| `pure_pursuit` | Pure-pursuit path tracking for a wheeled robot: current pose and a polyline path -> lookahead point, curvatur… |

## How to use it

- `pid_step` keeps no memory: pass the returned `state` into the next call. It includes anti-windup
  and output clamping.
- `diff_drive_wheel_speeds` scales both wheels together when a wheel limit is hit, preserving the
  curvature of the commanded arc.
- `diff_drive_odometry` integrates encoder increments with the exact arc model.
- `pure_pursuit` returns `(v, omega)` towards a lookahead point and `reached: true` at the goal.

## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py pid_step '{"setpoint": 1.0, "measurement": 0.2, "dt": 0.02, "kp": 2.0, "ki": 0.5, "kd": 0.01}'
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

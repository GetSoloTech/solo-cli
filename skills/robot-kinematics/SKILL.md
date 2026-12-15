---
name: robot-kinematics
description: Closed-form forward and inverse kinematics: Denavit-Hartenberg forward kinematics for any serial arm, analytic planar two-link IK, and SO-101 FK/IK with joint-limit checks. Use when you need joint angles for a Cartesian target or the pose for given joint angles, and an explicit 'unreachable' instead of a guess.
license: Apache-2.0. Complete terms in LICENSE.txt
---

# Robot Kinematics

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: *, so100, so101.

| Function | What it does |
| --- | --- |
| `dh_forward_kinematics` | Forward kinematics for any serial arm from standard Denavit-Hartenberg parameters |
| `planar_2link_ik` | Analytic inverse kinematics for a planar two-link arm |
| `so101_forward_kinematics` | SO-101 arm forward kinematics: joint angles [shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll]… |
| `so101_inverse_kinematics` | SO-101 arm closed-form inverse kinematics: gripper tip position (m) and tool pitch (default -pi/2, pointing s… |

## How to use it

- `so101_inverse_kinematics` takes a gripper tip `[x, y, z]` (m, base frame, z up) and returns 5 joint
  angles. It fails with `unreachable` or `joint_limit` rather than clamping. Check `fk_error_m`.
- `so101_forward_kinematics` is the inverse check; it also lists any `limit_violations`.
- `dh_forward_kinematics` works for any arm given standard DH rows `{a, alpha, d, theta_offset, type}`.
- `planar_2link_ik` returns both elbow solutions so you can choose; it never picks silently.
- Joint limits are in the model's zero convention (all links horizontal). Map them to your servo
  calibration before driving hardware.

## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py so101_forward_kinematics '{"joints": [0, 0.3, -0.9, -0.97, 0]}'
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

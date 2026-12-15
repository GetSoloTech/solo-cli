---
name: robot-safety
description: Safety checks that never move the robot: emergency stop and hold, workspace bounds, sphere-based collision clearance, and enforcing solo-router guardrails (speed and force caps). Use before executing any motion and whenever a stop is requested.
license: Apache-2.0. Complete terms in LICENSE.txt
---

# Robot Safety

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: *.

| Function | What it does |
| --- | --- |
| `apply_guardrails` | Enforce solo-router guardrails on a commanded motion: scale a Cartesian velocity to max_speed_mps and a comma… |
| `emergency_stop` | The fail-safe: stop all motion and hold position |
| `sphere_collision_check` | Sphere-swept collision check between robot spheres and obstacle spheres |
| `workspace_check` | Check that every point lies inside an axis-aligned workspace box shrunk by a margin |

## How to use it

- A stop request always wins: call `emergency_stop`; it cannot fail.
- Before executing a trajectory, run `workspace_check` on its tip positions and
  `sphere_collision_check` on robot spheres against known obstacles. Execute only if both return `ok`.
- `apply_guardrails` takes solo-router's `guardrails` object (`max_speed_mps`, `max_force_n`) and
  scales commands down, reporting what was `limited`.

## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py apply_guardrails '{}'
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

---
name: grid-navigation
description: Deterministic path planning on 2D occupancy grids: obstacle inflation for a robot radius and A* with fixed tie-breaking, returning cell and world-coordinate paths. Use for mobile robots, quadrupeds and humanoids moving through a mapped space.
license: Apache-2.0. Complete terms in LICENSE.txt
---

# Grid Navigation

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: *.

| Function | What it does |
| --- | --- |
| `astar_grid` | A* shortest path on a 2D occupancy grid (4- or 8-connected, no corner cutting) |
| `inflate_obstacles` | Grow every occupied cell by a radius (in cells, Euclidean) so a robot of that radius can be planned as a point |

## How to use it

1. Encode the map as strings, top row first: `.` free, anything else occupied.
2. Run `inflate_obstacles` with the robot radius in cells, then plan on the inflated grid.
3. Call `astar_grid` with `start` and `goal` as `[row, col]`; add `resolution` and `origin` for
   `path_world` in meters. Expect `no_path`, `blocked` or `budget_exceeded` as structured errors.
4. Track the path with `pure_pursuit` from the mobile-base-control skill.

Equal-cost alternatives are broken by (f, h, row, col), so a map always yields the same path.

## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py astar_grid '{"grid": ["....", ".##.", "...."], "start": [0, 0], "goal": [2, 3]}'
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

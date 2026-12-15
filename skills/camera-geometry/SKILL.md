---
name: camera-geometry
description: Frames, rotations and pinhole cameras: Euler/quaternion conversion, pose composition and inversion, point transforms, pixel deprojection and projection, and ray-casting a detection box onto the table to get an object's 3D position. Use to connect perception output (pixels, boxes) to robot coordinates.
license: Apache-2.0. Complete terms in LICENSE.txt
---

# Camera Geometry

Deterministic functions from [`solo.skills`](https://github.com/GetSoloTech/solo-cli/tree/main/solo/skills) in solo-cli. Embodiments: *.

| Function | What it does |
| --- | --- |
| `bbox_ground_point` | Ray-cast the bottom-centre of a 2D detection box onto a horizontal plane (e.g. the table) to get the object's… |
| `compose_poses` | Chain rigid transforms: returns T = poses[0] * poses[1] *  |
| `deproject_pixel` | Pinhole camera: pixel (u, v) plus metric depth -> 3D point in the camera frame (x right, y down, z forward) |
| `euler_to_quat` | Convert roll, pitch, yaw (radians, extrinsic XYZ / intrinsic ZYX) to a quaternion [x, y, z, w] |
| `invert_pose` | Invert a rigid transform (a_T_b -> b_T_a) |
| `project_point` | Pinhole camera: 3D point in the camera frame -> pixel (u, v) |
| `quat_to_euler` | Convert a quaternion [x, y, z, w] to roll, pitch, yaw in radians (ZYX convention) |
| `transform_points` | Express points given in frame B in frame A, using the pose a_T_b |

## How to use it

- Quaternions are `[x, y, z, w]`; poses are `{position, quaternion}` meaning `parent_T_child`.
- `bbox_ground_point` turns a detector box (e.g. Florence-2 output) plus camera intrinsics and
  `world_T_camera` into the object's position on a plane. This is how the SO-101 demo grounds objects.
- `deproject_pixel` uses a measured depth; `project_point` checks whether a point is in view.
- Camera axes are x right, y down, z forward.

## How to call

Run the helper with the function name and JSON arguments (see `REFERENCE.md` for every schema):

```bash
python scripts/run.py deproject_pixel '{"u": 320, "v": 240, "depth": 0.5, "intrinsics": {"fx": 600, "fy": 600, "cx": 320, "cy": 240}}'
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

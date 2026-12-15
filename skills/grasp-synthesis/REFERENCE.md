# grasp-synthesis reference

Generated from the solo-skills registry. Schemas are JSON Schema; every function returns the envelope `{skill, version, ok, result | error, digest}`.

## `place_pose` (v1.0.0)

Where to release a held object so it rests on a surface or inside a container: the release point above the target, the approach point, and the retreat point.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "target": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "target [x, y, z] (surface point or container floor centre), m"
    },
    "held_height": {
      "type": "number",
      "description": "height of the held object, m",
      "exclusiveMinimum": 0
    },
    "drop_height": {
      "type": "number",
      "description": "gap between object bottom and target at release, m",
      "minimum": 0,
      "default": 0.005
    },
    "approach_height": {
      "type": "number",
      "description": "m",
      "exclusiveMinimum": 0,
      "default": 0.06
    }
  },
  "required": [
    "target",
    "held_height"
  ]
}
```

## `top_down_grasp` (v1.0.0)

Top-down parallel-jaw grasp for a box or cylinder resting on a surface: chooses the jaw direction across the narrower side, the opening width with clearance, and returns pre-grasp, grasp and lift positions. Fails with 'too_wide' if the gripper cannot open far enough.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "center": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "object centre [x, y, z], m"
    },
    "size": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "box [length_x, width_y, height_z] in its own frame, or cylinder [diameter, diameter, height], m"
    },
    "yaw": {
      "type": "number",
      "description": "object yaw about z, rad",
      "default": 0.0
    },
    "max_opening": {
      "type": "number",
      "description": "gripper max jaw opening, m",
      "exclusiveMinimum": 0,
      "default": 0.046
    },
    "clearance": {
      "type": "number",
      "description": "extra opening on each side, m",
      "minimum": 0,
      "default": 0.004
    },
    "grasp_depth": {
      "type": "number",
      "description": "how far below the top to close the fingers, m",
      "minimum": 0,
      "default": 0.012
    },
    "approach_height": {
      "type": "number",
      "description": "pre-grasp height above the top, m",
      "exclusiveMinimum": 0,
      "default": 0.06
    },
    "lift_height": {
      "type": "number",
      "description": "lift height above the grasp, m",
      "exclusiveMinimum": 0,
      "default": 0.08
    }
  },
  "required": [
    "center",
    "size"
  ]
}
```

Example:

```bash
python scripts/run.py top_down_grasp '{"center": [0.2, 0.05, 0.0125], "size": [0.025, 0.025, 0.025]}'
```

Result (digest `2970b563a2d543a4…`):

```json
{
  "pregrasp": [
    0.2,
    0.05,
    0.085
  ],
  "grasp": [
    0.2,
    0.05,
    0.013
  ],
  "lift": [
    0.2,
    0.05,
    0.093
  ],
  "jaw_yaw": 0.0,
  "open_width": 0.041,
  "close_width": 0.024,
  "object_width": 0.025
}
```

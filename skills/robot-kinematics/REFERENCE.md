# robot-kinematics reference

Generated from the solo-skills registry. Schemas are JSON Schema; every function returns the envelope `{skill, version, ok, result | error, digest}`.

## `dh_forward_kinematics` (v1.0.0)

Forward kinematics for any serial arm from standard Denavit-Hartenberg parameters. Returns the end-effector pose and every joint frame origin.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "dh": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "a",
          "alpha",
          "d"
        ],
        "properties": {
          "a": {
            "type": "number",
            "description": "link length, m"
          },
          "alpha": {
            "type": "number",
            "description": "link twist, rad"
          },
          "d": {
            "type": "number",
            "description": "link offset, m"
          },
          "theta_offset": {
            "type": "number",
            "description": "joint angle offset, rad",
            "default": 0.0
          },
          "type": {
            "type": "string",
            "enum": [
              "revolute",
              "prismatic"
            ],
            "default": "revolute"
          }
        }
      },
      "minItems": 1,
      "maxItems": 16
    },
    "joints": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 1,
      "maxItems": 16,
      "description": "joint values (rad or m), one per DH row"
    }
  },
  "required": [
    "dh",
    "joints"
  ]
}
```

## `planar_2link_ik` (v1.0.0)

Analytic inverse kinematics for a planar two-link arm. Returns both elbow solutions; fails with 'unreachable' outside the annulus |l1-l2| <= r <= l1+l2.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "x": {
      "type": "number",
      "description": "target x, m"
    },
    "y": {
      "type": "number",
      "description": "target y, m"
    },
    "l1": {
      "type": "number",
      "description": "first link length, m",
      "exclusiveMinimum": 0
    },
    "l2": {
      "type": "number",
      "description": "second link length, m",
      "exclusiveMinimum": 0
    }
  },
  "required": [
    "x",
    "y",
    "l1",
    "l2"
  ]
}
```

## `so101_forward_kinematics` (v1.0.0)

SO-101 arm forward kinematics: joint angles [shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll] (rad) -> gripper tip position (m, z up, base at origin) and tool pitch.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "joints": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 5,
      "maxItems": 5,
      "description": "5 joint angles, rad"
    },
    "geometry": {
      "type": "object",
      "additionalProperties": false,
      "description": "SO-101 link lengths in meters; defaults are the stock arm",
      "properties": {
        "h0": {
          "type": "number",
          "description": "h0, m",
          "exclusiveMinimum": 0
        },
        "l1": {
          "type": "number",
          "description": "l1, m",
          "exclusiveMinimum": 0
        },
        "l2": {
          "type": "number",
          "description": "l2, m",
          "exclusiveMinimum": 0
        },
        "l3": {
          "type": "number",
          "description": "l3, m",
          "exclusiveMinimum": 0
        }
      }
    }
  },
  "required": [
    "joints"
  ]
}
```

Example:

```bash
python scripts/run.py so101_forward_kinematics '{"joints": [0, 0.3, -0.9, -0.97, 0]}'
```

Result (digest `e24497699b758a31…`):

```json
{
  "tip": [
    0.222314992,
    0.0,
    -0.03194636
  ],
  "tool_pitch": -1.57,
  "joint_names": [
    "shoulder_pan",
    "shoulder_lift",
    "elbow_flex",
    "wrist_flex",
    "wrist_roll"
  ],
  "limit_violations": []
}
```

## `so101_inverse_kinematics` (v1.0.0)

SO-101 arm closed-form inverse kinematics: gripper tip position (m) and tool pitch (default -pi/2, pointing straight down) -> 5 joint angles. Fails with 'unreachable' or 'joint_limit' instead of returning a pose the arm cannot reach.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "tip": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "target gripper tip [x, y, z] in meters, base frame, z up"
    },
    "tool_pitch": {
      "type": "number",
      "description": "tool pitch, rad; -pi/2 points down",
      "default": -1.5707963267948966
    },
    "elbow": {
      "type": "string",
      "enum": [
        "up",
        "down"
      ],
      "default": "up"
    },
    "wrist_roll": {
      "type": "number",
      "description": "wrist roll, rad",
      "default": 0.0
    },
    "enforce_limits": {
      "type": "boolean",
      "default": true
    },
    "geometry": {
      "type": "object",
      "additionalProperties": false,
      "description": "SO-101 link lengths in meters; defaults are the stock arm",
      "properties": {
        "h0": {
          "type": "number",
          "description": "h0, m",
          "exclusiveMinimum": 0
        },
        "l1": {
          "type": "number",
          "description": "l1, m",
          "exclusiveMinimum": 0
        },
        "l2": {
          "type": "number",
          "description": "l2, m",
          "exclusiveMinimum": 0
        },
        "l3": {
          "type": "number",
          "description": "l3, m",
          "exclusiveMinimum": 0
        }
      }
    }
  },
  "required": [
    "tip"
  ]
}
```

Example:

```bash
python scripts/run.py so101_inverse_kinematics '{"tip": [0.2, 0.0, 0.05]}'
```

Result (digest `78d1fba370251379…`):

```json
{
  "joints": [
    0.0,
    0.876147245,
    -1.248549434,
    -1.198394138,
    0.0
  ],
  "joint_names": [
    "shoulder_pan",
    "shoulder_lift",
    "elbow_flex",
    "wrist_flex",
    "wrist_roll"
  ],
  "fk_error_m": 0.0,
  "limit_violations": []
}
```

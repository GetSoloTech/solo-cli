# motion-trajectories reference

Generated from the solo-skills registry. Schemas are JSON Schema; every function returns the envelope `{skill, version, ok, result | error, digest}`.

## `cartesian_path` (v1.0.0)

Straight-line waypoints between 3D points at a fixed spacing, with the time each segment takes at a speed limit. Use it to turn sparse targets into a path a controller can track.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "waypoints": {
      "type": "array",
      "items": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 3,
        "maxItems": 3,
        "description": "[x, y, z]"
      },
      "minItems": 2,
      "maxItems": 256
    },
    "step": {
      "type": "number",
      "description": "max spacing between samples, m",
      "exclusiveMinimum": 0,
      "default": 0.005
    },
    "max_speed": {
      "type": "number",
      "description": "speed limit, m/s",
      "exclusiveMinimum": 0,
      "default": 0.1
    }
  },
  "required": [
    "waypoints"
  ]
}
```

## `joint_trajectory` (v1.0.0)

Synchronized multi-joint trapezoidal trajectory from start to goal: every joint starts and stops together, timed by the slowest joint under its velocity and acceleration limits.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "start": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 1,
      "maxItems": 32,
      "description": "start joint values"
    },
    "goal": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 1,
      "maxItems": 32,
      "description": "goal joint values"
    },
    "v_max": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 1,
      "maxItems": 32,
      "description": "per-joint velocity limits (or one value for all)"
    },
    "a_max": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 1,
      "maxItems": 32,
      "description": "per-joint acceleration limits (or one value for all)"
    },
    "hz": {
      "type": "number",
      "description": "sample rate, Hz",
      "exclusiveMinimum": 0,
      "maximum": 10000,
      "default": 50
    }
  },
  "required": [
    "start",
    "goal",
    "v_max",
    "a_max"
  ]
}
```

Example:

```bash
python scripts/run.py joint_trajectory '{"start": [0, 0], "goal": [1.0, -0.5], "v_max": [1.0], "a_max": [2.0], "hz": 10}'
```

Result (digest `588718a69dc0dd06…`):

```json
{
  "duration": 1.5,
  "t": [
    0.0,
    0.1,
    0.2,
    0.3,
    0.4,
    0.5,
    0.6,
    0.7,
    0.8,
    0.9,
    1.0,
    1.1,
    1.2,
    1.3,
    1.4,
    1.5
  ],
  "positions": [
    [
      0.0,
      0.0
    ],
    [
      0.01,
      -0.005
    ],
    [
      0.04,
      -0.02
    ],
    [
      0.09,
      -0.045
    ],
    [
      0.16,
      -0.08
    ],
    [
      0.25,
      -0.125
    ],
    [
      0.35,
      -0.175
    ],
    [
      0.45,
      -0.225
    ],
    [
      0.55,
      -0.275
    ],
    [
      0.65,
      -0.325
    ],
    [
      0.75,
      -0.375
    ],
    [
      0.84,
      -0.42
    ],
    [
      0.91,
      -0.455
    ],
    [
      0.96,
      -0.48
    ],
    [
      0.99,
      -0.495
    ],
    [
      1.0,
      -0.5
    ]
  ],
  "velocities": [
    [
      0.0,
      0.0
    ],
    [
      0.2,
      -0.1
    ],
    [
      0.4,
      -0.2
    ],
    [
      0.6,
      -0.3
    ],
    [
      0.8,
      -0.4
    ],
    [
      1.0,
      -0.5
    ],
    [
      1.0,
      -0.5
    ],
    [
      1.0,
      -0.5
    ],
    [
      1.0,
      -0.5
    ],
    [
      1.0,
      -0.5
    ],
    [
      1.0,
      -0.5
    ],
    [
      0.8,
      -0.4
    ],
    [
      0.6,
      -0.3
    ],
    [
      0.4,
      -0.2
    ],
    [
      0.2,
      -0.1
    ],
    [
      0.0,
      0.0
    ]
  ],
  "limiting_joint": 0
}
```

## `min_jerk_trajectory` (v1.0.0)

Minimum-jerk (quintic) rest-to-rest trajectory between two points of any dimension over a fixed duration. Smooth enough to send straight to position-controlled servos.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "start": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 1,
      "maxItems": 32,
      "description": "start point"
    },
    "goal": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 1,
      "maxItems": 32,
      "description": "goal point"
    },
    "duration": {
      "type": "number",
      "description": "seconds",
      "exclusiveMinimum": 0,
      "maximum": 600
    },
    "hz": {
      "type": "number",
      "description": "sample rate, Hz",
      "exclusiveMinimum": 0,
      "maximum": 10000,
      "default": 50
    }
  },
  "required": [
    "start",
    "goal",
    "duration"
  ]
}
```

## `trapezoidal_profile` (v1.0.0)

Rest-to-rest trapezoidal velocity profile for one axis. Returns duration, peak velocity and, if hz is given, sampled positions and velocities.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "distance": {
      "type": "number",
      "description": "signed travel, m or rad"
    },
    "v_max": {
      "type": "number",
      "description": "velocity limit",
      "exclusiveMinimum": 0
    },
    "a_max": {
      "type": "number",
      "description": "acceleration limit",
      "exclusiveMinimum": 0
    },
    "hz": {
      "type": "number",
      "description": "sample rate; omit for timing only",
      "exclusiveMinimum": 0,
      "maximum": 10000
    }
  },
  "required": [
    "distance",
    "v_max",
    "a_max"
  ]
}
```

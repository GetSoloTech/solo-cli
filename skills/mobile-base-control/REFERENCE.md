# mobile-base-control reference

Generated from the solo-skills registry. Schemas are JSON Schema; every function returns the envelope `{skill, version, ok, result | error, digest}`.

## `diff_drive_odometry` (v1.0.0)

Integrate wheel encoder increments into a new 2D pose using the exact arc model.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "pose": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "[x, y, theta] in m, m, rad"
    },
    "d_left": {
      "type": "number",
      "description": "left wheel travel since last step, m"
    },
    "d_right": {
      "type": "number",
      "description": "right wheel travel since last step, m"
    },
    "track_width": {
      "type": "number",
      "description": "wheel separation, m",
      "exclusiveMinimum": 0
    }
  },
  "required": [
    "pose",
    "d_left",
    "d_right",
    "track_width"
  ]
}
```

## `diff_drive_wheel_speeds` (v1.0.0)

Differential-drive inverse kinematics: body twist (v, omega) -> left/right wheel angular speeds. If a wheel limit is given, both wheels are scaled together so the path curvature is preserved.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "v": {
      "type": "number",
      "description": "forward speed, m/s"
    },
    "omega": {
      "type": "number",
      "description": "yaw rate, rad/s"
    },
    "wheel_radius": {
      "type": "number",
      "description": "m",
      "exclusiveMinimum": 0
    },
    "track_width": {
      "type": "number",
      "description": "wheel separation, m",
      "exclusiveMinimum": 0
    },
    "max_wheel_speed": {
      "type": "number",
      "description": "rad/s",
      "exclusiveMinimum": 0
    }
  },
  "required": [
    "v",
    "omega",
    "wheel_radius",
    "track_width"
  ]
}
```

## `pid_step` (v1.0.0)

One step of a PID controller (derivative on error) with integral anti-windup and output clamping. Pass the returned state into the next call.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "setpoint": {
      "type": "number",
      "description": "target"
    },
    "measurement": {
      "type": "number",
      "description": "measured value"
    },
    "dt": {
      "type": "number",
      "description": "seconds since last step",
      "exclusiveMinimum": 0
    },
    "kp": {
      "type": "number",
      "description": "proportional gain",
      "default": 1.0
    },
    "ki": {
      "type": "number",
      "description": "integral gain",
      "default": 0.0
    },
    "kd": {
      "type": "number",
      "description": "derivative gain",
      "default": 0.0
    },
    "output_limit": {
      "type": "number",
      "description": "|output| limit",
      "exclusiveMinimum": 0,
      "default": 1000000000.0
    },
    "integral_limit": {
      "type": "number",
      "description": "|integral| limit",
      "exclusiveMinimum": 0,
      "default": 1000000000.0
    },
    "state": {
      "type": "object",
      "additionalProperties": false,
      "properties": {
        "integral": {
          "type": "number"
        },
        "prev_error": {
          "type": "number"
        }
      },
      "description": "state returned by the previous call; omit on the first step"
    }
  },
  "required": [
    "setpoint",
    "measurement",
    "dt"
  ]
}
```

Example:

```bash
python scripts/run.py pid_step '{"setpoint": 1.0, "measurement": 0.2, "dt": 0.02, "kp": 2.0, "ki": 0.5, "kd": 0.01}'
```

Result (digest `298c9828d8040330…`):

```json
{
  "output": 1.608,
  "error": 0.8,
  "saturated": false,
  "state": {
    "integral": 0.016,
    "prev_error": 0.8
  }
}
```

## `pure_pursuit` (v1.0.0)

Pure-pursuit path tracking for a wheeled robot: current pose and a polyline path -> lookahead point, curvature and the (v, omega) command. Reports when the goal is reached.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "pose": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "[x, y, theta] in m, m, rad"
    },
    "path": {
      "type": "array",
      "items": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 2,
        "maxItems": 2,
        "description": "[x, y]"
      },
      "minItems": 1,
      "maxItems": 10000
    },
    "lookahead": {
      "type": "number",
      "description": "lookahead distance, m",
      "exclusiveMinimum": 0,
      "default": 0.3
    },
    "speed": {
      "type": "number",
      "description": "cruise speed, m/s",
      "exclusiveMinimum": 0,
      "default": 0.3
    },
    "goal_tolerance": {
      "type": "number",
      "description": "m",
      "exclusiveMinimum": 0,
      "default": 0.05
    },
    "max_omega": {
      "type": "number",
      "description": "rad/s",
      "exclusiveMinimum": 0,
      "default": 2.0
    }
  },
  "required": [
    "pose",
    "path"
  ]
}
```

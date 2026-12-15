# robot-safety reference

Generated from the solo-skills registry. Schemas are JSON Schema; every function returns the envelope `{skill, version, ok, result | error, digest}`.

## `apply_guardrails` (v1.0.0)

Enforce solo-router guardrails on a commanded motion: scale a Cartesian velocity to max_speed_mps and a commanded force to max_force_n, keeping direction. Returns what was limited so the caller can log it.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "velocity": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "commanded Cartesian velocity [vx, vy, vz], m/s"
    },
    "force": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "commanded force [fx, fy, fz], N"
    },
    "guardrails": {
      "type": "object",
      "description": "solo-router guardrails object",
      "properties": {
        "max_speed_mps": {
          "type": "number",
          "description": "m/s",
          "exclusiveMinimum": 0
        },
        "max_force_n": {
          "type": "number",
          "description": "N",
          "exclusiveMinimum": 0
        }
      },
      "additionalProperties": true
    }
  },
  "required": [
    "guardrails"
  ]
}
```

## `emergency_stop` (v1.0.0)

The fail-safe: stop all motion and hold position. Takes no decisions and cannot fail. This is what solo-router's safety-controller returns.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "reason": {
      "type": "string",
      "maxLength": 500,
      "default": "stop requested"
    }
  },
  "required": []
}
```

## `sphere_collision_check` (v1.0.0)

Sphere-swept collision check between robot spheres and obstacle spheres. Returns every pair closer than the safety distance and the minimum clearance.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "robot": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "center",
          "radius"
        ],
        "properties": {
          "name": {
            "type": "string",
            "maxLength": 128
          },
          "center": {
            "type": "array",
            "items": {
              "type": "number"
            },
            "minItems": 3,
            "maxItems": 3,
            "description": "[x, y, z], m"
          },
          "radius": {
            "type": "number",
            "description": "m",
            "minimum": 0
          }
        }
      },
      "minItems": 1,
      "maxItems": 256
    },
    "obstacles": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "center",
          "radius"
        ],
        "properties": {
          "name": {
            "type": "string",
            "maxLength": 128
          },
          "center": {
            "type": "array",
            "items": {
              "type": "number"
            },
            "minItems": 3,
            "maxItems": 3,
            "description": "[x, y, z], m"
          },
          "radius": {
            "type": "number",
            "description": "m",
            "minimum": 0
          }
        }
      },
      "maxItems": 4096
    },
    "safety_distance": {
      "type": "number",
      "description": "m",
      "minimum": 0,
      "default": 0.01
    }
  },
  "required": [
    "robot",
    "obstacles"
  ]
}
```

## `workspace_check` (v1.0.0)

Check that every point lies inside an axis-aligned workspace box shrunk by a margin. Returns the indices and per-axis violations of points outside.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "points": {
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
      "minItems": 1,
      "maxItems": 20000
    },
    "min": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "box minimum [x, y, z], m"
    },
    "max": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "box maximum [x, y, z], m"
    },
    "margin": {
      "type": "number",
      "description": "m",
      "minimum": 0,
      "default": 0.0
    }
  },
  "required": [
    "points",
    "min",
    "max"
  ]
}
```

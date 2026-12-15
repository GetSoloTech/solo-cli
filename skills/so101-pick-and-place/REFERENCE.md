# so101-pick-and-place reference

Generated from the solo-skills registry. Schemas are JSON Schema; every function returns the envelope `{skill, version, ok, result | error, digest}`.

## `go_home` (v1.0.0)

Return the SO-101 gripper to its home pose. Deterministic: returns IK joint waypoints and the new world state.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "objects": {
      "type": "object",
      "description": "object name -> [x, y, z] centre in the arm base frame, m",
      "additionalProperties": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 3,
        "maxItems": 3,
        "description": "[x, y, z]"
      }
    },
    "state": {
      "type": "object",
      "additionalProperties": false,
      "description": "world state returned by the previous call; omit to start at home with an open gripper",
      "properties": {
        "tip": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "gripper tip [x, y, z], m"
        },
        "gripper": {
          "type": "number",
          "description": "jaw opening, m",
          "minimum": 0
        },
        "holding": {
          "type": [
            "string",
            "null"
          ],
          "maxLength": 128
        }
      }
    },
    "containers": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 128
      },
      "maxItems": 64,
      "description": "objects that things are put into; default: names containing bowl, bin, box, basket, tray, cup or plate"
    },
    "max_speed": {
      "type": "number",
      "description": "tip speed limit, m/s (solo-router guardrails.max_speed_mps)",
      "exclusiveMinimum": 0,
      "default": 0.15
    },
    "hz": {
      "type": "number",
      "description": "joint waypoint rate, Hz; 0 returns only the key poses",
      "minimum": 0,
      "maximum": 1000,
      "default": 0
    },
    "enforce_limits": {
      "type": "boolean",
      "default": true
    },
    "object": {
      "type": "string",
      "maxLength": 128,
      "description": "ignored",
      "default": ""
    }
  },
  "required": [
    "objects"
  ]
}
```

## `grasp` (v1.0.0)

Descend onto an object, close the gripper and pick it up. Fails with grasp_missed if nothing ends up between the jaws. Deterministic: returns IK joint waypoints and the new world state.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "objects": {
      "type": "object",
      "description": "object name -> [x, y, z] centre in the arm base frame, m",
      "additionalProperties": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 3,
        "maxItems": 3,
        "description": "[x, y, z]"
      }
    },
    "state": {
      "type": "object",
      "additionalProperties": false,
      "description": "world state returned by the previous call; omit to start at home with an open gripper",
      "properties": {
        "tip": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "gripper tip [x, y, z], m"
        },
        "gripper": {
          "type": "number",
          "description": "jaw opening, m",
          "minimum": 0
        },
        "holding": {
          "type": [
            "string",
            "null"
          ],
          "maxLength": 128
        }
      }
    },
    "containers": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 128
      },
      "maxItems": 64,
      "description": "objects that things are put into; default: names containing bowl, bin, box, basket, tray, cup or plate"
    },
    "max_speed": {
      "type": "number",
      "description": "tip speed limit, m/s (solo-router guardrails.max_speed_mps)",
      "exclusiveMinimum": 0,
      "default": 0.15
    },
    "hz": {
      "type": "number",
      "description": "joint waypoint rate, Hz; 0 returns only the key poses",
      "minimum": 0,
      "maximum": 1000,
      "default": 0
    },
    "enforce_limits": {
      "type": "boolean",
      "default": true
    },
    "object": {
      "type": "string",
      "maxLength": 128,
      "description": "object name, as in objects"
    }
  },
  "required": [
    "objects",
    "object"
  ]
}
```

## `lift` (v1.0.0)

Raise the gripper straight up to carry height. Deterministic: returns IK joint waypoints and the new world state.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "objects": {
      "type": "object",
      "description": "object name -> [x, y, z] centre in the arm base frame, m",
      "additionalProperties": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 3,
        "maxItems": 3,
        "description": "[x, y, z]"
      }
    },
    "state": {
      "type": "object",
      "additionalProperties": false,
      "description": "world state returned by the previous call; omit to start at home with an open gripper",
      "properties": {
        "tip": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "gripper tip [x, y, z], m"
        },
        "gripper": {
          "type": "number",
          "description": "jaw opening, m",
          "minimum": 0
        },
        "holding": {
          "type": [
            "string",
            "null"
          ],
          "maxLength": 128
        }
      }
    },
    "containers": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 128
      },
      "maxItems": 64,
      "description": "objects that things are put into; default: names containing bowl, bin, box, basket, tray, cup or plate"
    },
    "max_speed": {
      "type": "number",
      "description": "tip speed limit, m/s (solo-router guardrails.max_speed_mps)",
      "exclusiveMinimum": 0,
      "default": 0.15
    },
    "hz": {
      "type": "number",
      "description": "joint waypoint rate, Hz; 0 returns only the key poses",
      "minimum": 0,
      "maximum": 1000,
      "default": 0
    },
    "enforce_limits": {
      "type": "boolean",
      "default": true
    },
    "object": {
      "type": "string",
      "maxLength": 128,
      "description": "ignored",
      "default": ""
    }
  },
  "required": [
    "objects"
  ]
}
```

## `move_above` (v1.0.0)

Move the SO-101 gripper above an object (hover height, or carry height while holding). Deterministic: returns IK joint waypoints and the new world state.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "objects": {
      "type": "object",
      "description": "object name -> [x, y, z] centre in the arm base frame, m",
      "additionalProperties": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 3,
        "maxItems": 3,
        "description": "[x, y, z]"
      }
    },
    "state": {
      "type": "object",
      "additionalProperties": false,
      "description": "world state returned by the previous call; omit to start at home with an open gripper",
      "properties": {
        "tip": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "gripper tip [x, y, z], m"
        },
        "gripper": {
          "type": "number",
          "description": "jaw opening, m",
          "minimum": 0
        },
        "holding": {
          "type": [
            "string",
            "null"
          ],
          "maxLength": 128
        }
      }
    },
    "containers": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 128
      },
      "maxItems": 64,
      "description": "objects that things are put into; default: names containing bowl, bin, box, basket, tray, cup or plate"
    },
    "max_speed": {
      "type": "number",
      "description": "tip speed limit, m/s (solo-router guardrails.max_speed_mps)",
      "exclusiveMinimum": 0,
      "default": 0.15
    },
    "hz": {
      "type": "number",
      "description": "joint waypoint rate, Hz; 0 returns only the key poses",
      "minimum": 0,
      "maximum": 1000,
      "default": 0
    },
    "enforce_limits": {
      "type": "boolean",
      "default": true
    },
    "object": {
      "type": "string",
      "maxLength": 128,
      "description": "object name, as in objects"
    }
  },
  "required": [
    "objects",
    "object"
  ]
}
```

## `release` (v1.0.0)

Release the held object: over a container it drops inside, otherwise it is set down on the table. With a container name, moves over it first. Deterministic: returns IK joint waypoints and the new world state.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "objects": {
      "type": "object",
      "description": "object name -> [x, y, z] centre in the arm base frame, m",
      "additionalProperties": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 3,
        "maxItems": 3,
        "description": "[x, y, z]"
      }
    },
    "state": {
      "type": "object",
      "additionalProperties": false,
      "description": "world state returned by the previous call; omit to start at home with an open gripper",
      "properties": {
        "tip": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "gripper tip [x, y, z], m"
        },
        "gripper": {
          "type": "number",
          "description": "jaw opening, m",
          "minimum": 0
        },
        "holding": {
          "type": [
            "string",
            "null"
          ],
          "maxLength": 128
        }
      }
    },
    "containers": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 128
      },
      "maxItems": 64,
      "description": "objects that things are put into; default: names containing bowl, bin, box, basket, tray, cup or plate"
    },
    "max_speed": {
      "type": "number",
      "description": "tip speed limit, m/s (solo-router guardrails.max_speed_mps)",
      "exclusiveMinimum": 0,
      "default": 0.15
    },
    "hz": {
      "type": "number",
      "description": "joint waypoint rate, Hz; 0 returns only the key poses",
      "minimum": 0,
      "maximum": 1000,
      "default": 0
    },
    "enforce_limits": {
      "type": "boolean",
      "default": true
    },
    "object": {
      "type": "string",
      "maxLength": 128,
      "description": "ignored",
      "default": ""
    }
  },
  "required": [
    "objects"
  ]
}
```

## `so101_execute_plan` (v1.0.0)

Execute a whole SO-101 pick-and-place plan, given as planner text (one skill call per line, e.g. 'move_above(red_cube)') or as a list of calls. Stops at the first failing step and returns a hold action instead of guessing.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "objects": {
      "type": "object",
      "description": "object name -> [x, y, z] centre in the arm base frame, m",
      "additionalProperties": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 3,
        "maxItems": 3,
        "description": "[x, y, z]"
      }
    },
    "state": {
      "type": "object",
      "additionalProperties": false,
      "description": "world state returned by the previous call; omit to start at home with an open gripper",
      "properties": {
        "tip": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "gripper tip [x, y, z], m"
        },
        "gripper": {
          "type": "number",
          "description": "jaw opening, m",
          "minimum": 0
        },
        "holding": {
          "type": [
            "string",
            "null"
          ],
          "maxLength": 128
        }
      }
    },
    "containers": {
      "type": "array",
      "items": {
        "type": "string",
        "maxLength": 128
      },
      "maxItems": 64,
      "description": "objects that things are put into; default: names containing bowl, bin, box, basket, tray, cup or plate"
    },
    "max_speed": {
      "type": "number",
      "description": "tip speed limit, m/s (solo-router guardrails.max_speed_mps)",
      "exclusiveMinimum": 0,
      "default": 0.15
    },
    "hz": {
      "type": "number",
      "description": "joint waypoint rate, Hz; 0 returns only the key poses",
      "minimum": 0,
      "maximum": 1000,
      "default": 0
    },
    "enforce_limits": {
      "type": "boolean",
      "default": true
    },
    "plan": {
      "type": "string",
      "maxLength": 20000,
      "description": "planner output text"
    },
    "calls": {
      "type": "array",
      "maxItems": 256,
      "items": {
        "type": "object",
        "required": [
          "skill"
        ],
        "additionalProperties": false,
        "properties": {
          "skill": {
            "type": "string",
            "enum": [
              "move_above",
              "grasp",
              "lift",
              "release",
              "go_home"
            ]
          },
          "args": {
            "type": "object",
            "additionalProperties": false,
            "properties": {
              "object": {
                "type": "string",
                "maxLength": 128
              }
            }
          }
        }
      }
    }
  },
  "required": [
    "objects"
  ]
}
```

Example:

```bash
python scripts/run.py so101_execute_plan '{"objects": {"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.18, -0.08, 0.0]}, "plan": "move_above(red_cube)\ngrasp(red_cube)\nlift()\nmove_above(bowl)\nrelease(bowl)\ngo_home()"}'
```

Result (digest `97f5d47571a8030b…`):

```json
{
  "state": {
    "tip": [
      0.14,
      0.0,
      0.17
    ],
    "gripper": 0.046,
    "holding": null
  },
  "objects": {
    "bowl": [
      0.18,
      -0.08,
      0.0
    ],
    "red_cube": [
      0.18,
      -0.08,
      0.0185
    ]
  },
  "waypoints": [
    {
      "t": 0.769559759,
      "tip": [
        0.2,
        0.05,
        0.085
      ],
      "joints": [
        0.244978663,
        0.900160041,
        -1.018043699,
        -1.452912669,
        0.0
      ],
      "gripper": 0.046,
      "label": "move_above(red_cube)"
    },
    {
      "t": 1.252893092,
      "tip": [
        0.2,
        0.05,
        0.0125
      ],
      "joints": [
        0.244978663,
        0.673805336,
        -1.21788222,
        -1.026719443,
        0.0
      ],
      "gripper": 0.046,
      "label": "grasp(red_cube):descend"
    },
    {
      "t": 1.552893092,
      "tip": [
        0.2,
        0.05,
        0.0125
      ],
      "joints": [
        0.244978663,
        0.673805336,
        -1.21788222,
        -1.026719443,
        0.0
      ],
      "gripper": 0.027,
      "label": "grasp(red_cube):close"
    },
    {
      "t": 2.269559759,
      "tip": [
        0.2,
        0.05,
        0.12
      ],
      "joints": [
        0.244978663,
        0.894871917,
        -0.749882674,
        -1.71578557,
        0.0
      ],
      "gripper": 0.027,
      "label": "lift()"
    },
    {
      "t": 3.146422855,
      "tip": [
        0.18,
        -0.08,
        0.1
  ... (truncated)
```

# camera-geometry reference

Generated from the solo-skills registry. Schemas are JSON Schema; every function returns the envelope `{skill, version, ok, result | error, digest}`.

## `bbox_ground_point` (v1.0.0)

Ray-cast the bottom-centre of a 2D detection box onto a horizontal plane (e.g. the table) to get the object's 3D position. Deterministic replacement for a learned depth estimate.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "bbox": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 4,
      "maxItems": 4,
      "description": "[x_min, y_min, x_max, y_max] in pixels"
    },
    "intrinsics": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "fx",
        "fy",
        "cx",
        "cy"
      ],
      "properties": {
        "fx": {
          "type": "number",
          "description": "focal length x, px",
          "exclusiveMinimum": 0
        },
        "fy": {
          "type": "number",
          "description": "focal length y, px",
          "exclusiveMinimum": 0
        },
        "cx": {
          "type": "number",
          "description": "principal point x, px"
        },
        "cy": {
          "type": "number",
          "description": "principal point y, px"
        }
      }
    },
    "cam_pose": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "position",
        "quaternion"
      ],
      "properties": {
        "position": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "x, y, z in meters"
        },
        "quaternion": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 4,
          "maxItems": 4,
          "description": "rotation as [x, y, z, w]"
        }
      },
      "description": "world_T_camera, camera axes x right, y down, z forward"
    },
    "plane_z": {
      "type": "number",
      "description": "height of the support plane in the world frame, m",
      "default": 0.0
    },
    "anchor": {
      "type": "string",
      "enum": [
        "bottom_center",
        "center"
      ],
      "default": "bottom_center"
    }
  },
  "required": [
    "bbox",
    "intrinsics",
    "cam_pose"
  ]
}
```

## `compose_poses` (v1.0.0)

Chain rigid transforms: returns T = poses[0] * poses[1] * ... (e.g. world_T_base, base_T_cam).

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "poses": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "position",
          "quaternion"
        ],
        "properties": {
          "position": {
            "type": "array",
            "items": {
              "type": "number"
            },
            "minItems": 3,
            "maxItems": 3,
            "description": "x, y, z in meters"
          },
          "quaternion": {
            "type": "array",
            "items": {
              "type": "number"
            },
            "minItems": 4,
            "maxItems": 4,
            "description": "rotation as [x, y, z, w]"
          }
        }
      },
      "minItems": 1,
      "maxItems": 32,
      "description": "poses to multiply, left to right"
    }
  },
  "required": [
    "poses"
  ]
}
```

## `deproject_pixel` (v1.0.0)

Pinhole camera: pixel (u, v) plus metric depth -> 3D point in the camera frame (x right, y down, z forward). Optionally transform to the world with cam_pose.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "u": {
      "type": "number",
      "description": "pixel column"
    },
    "v": {
      "type": "number",
      "description": "pixel row"
    },
    "depth": {
      "type": "number",
      "description": "depth along the optical axis, m",
      "exclusiveMinimum": 0
    },
    "intrinsics": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "fx",
        "fy",
        "cx",
        "cy"
      ],
      "properties": {
        "fx": {
          "type": "number",
          "description": "focal length x, px",
          "exclusiveMinimum": 0
        },
        "fy": {
          "type": "number",
          "description": "focal length y, px",
          "exclusiveMinimum": 0
        },
        "cx": {
          "type": "number",
          "description": "principal point x, px"
        },
        "cy": {
          "type": "number",
          "description": "principal point y, px"
        }
      }
    },
    "cam_pose": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "position",
        "quaternion"
      ],
      "properties": {
        "position": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "x, y, z in meters"
        },
        "quaternion": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 4,
          "maxItems": 4,
          "description": "rotation as [x, y, z, w]"
        }
      },
      "description": "world_T_camera (optional)"
    }
  },
  "required": [
    "u",
    "v",
    "depth",
    "intrinsics"
  ]
}
```

Example:

```bash
python scripts/run.py deproject_pixel '{"u": 320, "v": 240, "depth": 0.5, "intrinsics": {"fx": 600, "fy": 600, "cx": 320, "cy": 240}}'
```

Result (digest `6c07ae3906690bc3…`):

```json
{
  "point_camera": [
    0.0,
    0.0,
    0.5
  ]
}
```

## `euler_to_quat` (v1.0.0)

Convert roll, pitch, yaw (radians, extrinsic XYZ / intrinsic ZYX) to a quaternion [x, y, z, w].

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "roll": {
      "type": "number",
      "description": "rotation about x, rad"
    },
    "pitch": {
      "type": "number",
      "description": "rotation about y, rad"
    },
    "yaw": {
      "type": "number",
      "description": "rotation about z, rad"
    }
  },
  "required": [
    "roll",
    "pitch",
    "yaw"
  ]
}
```

Example:

```bash
python scripts/run.py euler_to_quat '{"roll": 0, "pitch": 0, "yaw": 1.5707963268}'
```

Result (digest `2c595ab24507adcc…`):

```json
{
  "quaternion": [
    0.0,
    0.0,
    0.707106781,
    0.707106781
  ]
}
```

## `invert_pose` (v1.0.0)

Invert a rigid transform (a_T_b -> b_T_a).

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "pose": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "position",
        "quaternion"
      ],
      "properties": {
        "position": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "x, y, z in meters"
        },
        "quaternion": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 4,
          "maxItems": 4,
          "description": "rotation as [x, y, z, w]"
        }
      }
    }
  },
  "required": [
    "pose"
  ]
}
```

## `project_point` (v1.0.0)

Pinhole camera: 3D point in the camera frame -> pixel (u, v). Reports whether it is in front of the camera and inside the image.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "point": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 3,
      "maxItems": 3,
      "description": "point in camera frame, m"
    },
    "intrinsics": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "fx",
        "fy",
        "cx",
        "cy"
      ],
      "properties": {
        "fx": {
          "type": "number",
          "description": "focal length x, px",
          "exclusiveMinimum": 0
        },
        "fy": {
          "type": "number",
          "description": "focal length y, px",
          "exclusiveMinimum": 0
        },
        "cx": {
          "type": "number",
          "description": "principal point x, px"
        },
        "cy": {
          "type": "number",
          "description": "principal point y, px"
        }
      }
    },
    "width": {
      "type": "integer",
      "minimum": 1,
      "description": "image width, px"
    },
    "height": {
      "type": "integer",
      "minimum": 1,
      "description": "image height, px"
    }
  },
  "required": [
    "point",
    "intrinsics"
  ]
}
```

## `quat_to_euler` (v1.0.0)

Convert a quaternion [x, y, z, w] to roll, pitch, yaw in radians (ZYX convention).

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "quaternion": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 4,
      "maxItems": 4,
      "description": "rotation as [x, y, z, w]"
    }
  },
  "required": [
    "quaternion"
  ]
}
```

## `transform_points` (v1.0.0)

Express points given in frame B in frame A, using the pose a_T_b.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "pose": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "position",
        "quaternion"
      ],
      "properties": {
        "position": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 3,
          "maxItems": 3,
          "description": "x, y, z in meters"
        },
        "quaternion": {
          "type": "array",
          "items": {
            "type": "number"
          },
          "minItems": 4,
          "maxItems": 4,
          "description": "rotation as [x, y, z, w]"
        }
      }
    },
    "points": {
      "type": "array",
      "items": {
        "type": "array",
        "items": {
          "type": "number"
        },
        "minItems": 3,
        "maxItems": 3,
        "description": "point"
      },
      "minItems": 1,
      "maxItems": 4096
    }
  },
  "required": [
    "pose",
    "points"
  ]
}
```

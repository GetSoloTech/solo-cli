# grid-navigation reference

Generated from the solo-skills registry. Schemas are JSON Schema; every function returns the envelope `{skill, version, ok, result | error, digest}`.

## `astar_grid` (v1.0.0)

A* shortest path on a 2D occupancy grid (4- or 8-connected, no corner cutting). Ties are broken by (f, h, row, col), so equal-cost maps always return the same path. Optionally returns world coordinates from a resolution and origin.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "grid": {
      "type": "array",
      "minItems": 1,
      "maxItems": 2000,
      "items": {
        "type": "string",
        "maxLength": 2000
      },
      "description": "occupancy rows, top row first; '.' free, '#' occupied (any char but '.' is occupied)"
    },
    "start": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 2,
      "maxItems": 2,
      "description": "[row, col]"
    },
    "goal": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 2,
      "maxItems": 2,
      "description": "[row, col]"
    },
    "connectivity": {
      "type": "integer",
      "enum": [
        4,
        8
      ],
      "default": 8
    },
    "max_expansions": {
      "type": "integer",
      "description": "search budget",
      "minimum": 1,
      "maximum": 1000000,
      "default": 200000
    },
    "resolution": {
      "type": "number",
      "description": "meters per cell",
      "exclusiveMinimum": 0
    },
    "origin": {
      "type": "array",
      "items": {
        "type": "number"
      },
      "minItems": 2,
      "maxItems": 2,
      "description": "world [x, y] of the centre of cell [0, 0]; rows grow along -y"
    }
  },
  "required": [
    "grid",
    "start",
    "goal"
  ]
}
```

Example:

```bash
python scripts/run.py astar_grid '{"grid": ["....", ".##.", "...."], "start": [0, 0], "goal": [2, 3]}'
```

Result (digest `8df730053200c59e…`):

```json
{
  "path": [
    [
      0,
      0
    ],
    [
      0,
      1
    ],
    [
      0,
      2
    ],
    [
      0,
      3
    ],
    [
      1,
      3
    ],
    [
      2,
      3
    ]
  ],
  "cost": 5.0,
  "expansions": 6
}
```

## `inflate_obstacles` (v1.0.0)

Grow every occupied cell by a radius (in cells, Euclidean) so a robot of that radius can be planned as a point.

Parameters:

```json
{
  "type": "object",
  "additionalProperties": false,
  "properties": {
    "grid": {
      "type": "array",
      "minItems": 1,
      "maxItems": 2000,
      "items": {
        "type": "string",
        "maxLength": 2000
      },
      "description": "occupancy rows, top row first; '.' free, '#' occupied (any char but '.' is occupied)"
    },
    "radius": {
      "type": "integer",
      "description": "inflation radius, cells",
      "minimum": 0,
      "maximum": 50
    }
  },
  "required": [
    "grid",
    "radius"
  ]
}
```

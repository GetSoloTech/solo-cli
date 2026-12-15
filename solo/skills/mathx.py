"""Small, dependency-free math helpers and schema shorthands used by the skills.

Pure Python on purpose: no BLAS, no threading, no platform-specific reductions, so the
order of every floating-point operation is fixed by the source code.
"""

from __future__ import annotations

import math

from .core import SkillError

# ------------------------------------------------------------------ schema shorthands


def num(description: str, **kw) -> dict:
    return {"type": "number", "description": description, **kw}


def integer(description: str, **kw) -> dict:
    return {"type": "integer", "description": description, **kw}


def vec(n: int, description: str, **kw) -> dict:
    return {"type": "array", "items": {"type": "number"}, "minItems": n, "maxItems": n,
            "description": description, **kw}


def nums(description: str, min_items: int = 1, max_items: int = 64, **kw) -> dict:
    return {"type": "array", "items": {"type": "number"}, "minItems": min_items, "maxItems": max_items,
            "description": description, **kw}


def obj(properties: dict, required: list[str] | None = None) -> dict:
    return {"properties": properties, "required": required or []}


# ------------------------------------------------------------------ scalars


def clamp(x: float, lo: float, hi: float) -> float:
    return lo if x < lo else hi if x > hi else x


def wrap_angle(a: float) -> float:
    """Wrap to [-pi, pi)."""
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def require(cond: bool, code: str, message: str) -> None:
    if not cond:
        raise SkillError(code, message)


# ------------------------------------------------------------------ 3-vectors


def add(a, b):
    return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]


def sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def scale(a, s):
    return [a[0] * s, a[1] * s, a[2] * s]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def norm(a):
    return math.sqrt(dot(a, a))


# ------------------------------------------------------------------ 4x4 homogeneous matrices


def mat_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]


def mat_identity():
    return [[1.0 if i == j else 0.0 for j in range(4)] for i in range(4)]


def mat_apply(m, p):
    return [m[i][0] * p[0] + m[i][1] * p[1] + m[i][2] * p[2] + m[i][3] for i in range(3)]


def rot_to_quat(r):
    """Rotation matrix (3x3 upper-left of r) -> quaternion [x, y, z, w], w >= 0."""
    tr = r[0][0] + r[1][1] + r[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        w, x, y, z = 0.25 * s, (r[2][1] - r[1][2]) / s, (r[0][2] - r[2][0]) / s, (r[1][0] - r[0][1]) / s
    elif r[0][0] > r[1][1] and r[0][0] > r[2][2]:
        s = math.sqrt(1.0 + r[0][0] - r[1][1] - r[2][2]) * 2
        w, x, y, z = (r[2][1] - r[1][2]) / s, 0.25 * s, (r[0][1] + r[1][0]) / s, (r[0][2] + r[2][0]) / s
    elif r[1][1] > r[2][2]:
        s = math.sqrt(1.0 + r[1][1] - r[0][0] - r[2][2]) * 2
        w, x, y, z = (r[0][2] - r[2][0]) / s, (r[0][1] + r[1][0]) / s, 0.25 * s, (r[1][2] + r[2][1]) / s
    else:
        s = math.sqrt(1.0 + r[2][2] - r[0][0] - r[1][1]) * 2
        w, x, y, z = (r[1][0] - r[0][1]) / s, (r[0][2] + r[2][0]) / s, (r[1][2] + r[2][1]) / s, 0.25 * s
    q = [x, y, z, w]
    if w < 0:
        q = [-c for c in q]
    n = math.sqrt(sum(c * c for c in q))
    return [c / n for c in q]


def quat_to_rot(q):
    x, y, z, w = q
    n = math.sqrt(x * x + y * y + z * z + w * w)
    require(n > 1e-12, "invalid_args", "quaternion has zero length")
    x, y, z, w = x / n, y / n, z / n, w / n
    return [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]


def pose_to_mat(position, quaternion):
    r = quat_to_rot(quaternion)
    return [r[0] + [position[0]], r[1] + [position[1]], r[2] + [position[2]], [0.0, 0.0, 0.0, 1.0]]


def mat_to_pose(m):
    return {"position": [m[0][3], m[1][3], m[2][3]], "quaternion": rot_to_quat(m)}


def mat_inverse_rigid(m):
    r_t = [[m[j][i] for j in range(3)] for i in range(3)]
    t = [m[0][3], m[1][3], m[2][3]]
    nt = [-(r_t[i][0] * t[0] + r_t[i][1] * t[1] + r_t[i][2] * t[2]) for i in range(3)]
    return [r_t[0] + [nt[0]], r_t[1] + [nt[1]], r_t[2] + [nt[2]], [0.0, 0.0, 0.0, 1.0]]

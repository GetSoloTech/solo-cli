"""Closed-form kinematics. No iterative solvers, so there is no tolerance or seed to vary."""

from __future__ import annotations

import math

from ..core import skill
from ..mathx import clamp, mat_identity, mat_mul, mat_to_pose, num, nums, obj, require

# SO-101 geometry in meters (approximate, matches the solo-router SO-101 demo). Override per robot.
SO101 = {"h0": 0.105, "l1": 0.116, "l2": 0.135, "l3": 0.095}
# Joint limits in radians, in this model's zero convention: every angle zero means the upper arm,
# forearm and gripper point straight out horizontally. They approximate the stock SO-101 range;
# map them onto your servo calibration before sending commands to hardware.
SO101_LIMITS = {
    "shoulder_pan": [-1.92, 1.92], "shoulder_lift": [-0.35, 2.6], "elbow_flex": [-2.8, 0.35],
    "wrist_flex": [-2.8, 1.75], "wrist_roll": [-2.74, 2.84],
}
SO101_JOINTS = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]

GEOMETRY = {"type": "object", "additionalProperties": False,
            "description": "SO-101 link lengths in meters; defaults are the stock arm",
            "properties": {k: num(f"{k}, m", exclusiveMinimum=0) for k in SO101}}

DH_ROW = {"type": "object", "additionalProperties": False, "required": ["a", "alpha", "d"],
          "properties": {"a": num("link length, m"), "alpha": num("link twist, rad"), "d": num("link offset, m"),
                         "theta_offset": num("joint angle offset, rad", default=0.0),
                         "type": {"type": "string", "enum": ["revolute", "prismatic"], "default": "revolute"}}}


@skill("dh_forward_kinematics", category="kinematics",
       description="Forward kinematics for any serial arm from standard Denavit-Hartenberg parameters. "
                   "Returns the end-effector pose and every joint frame origin.",
       params=obj({"dh": {"type": "array", "items": DH_ROW, "minItems": 1, "maxItems": 16},
                   "joints": nums("joint values (rad or m), one per DH row", max_items=16)}, ["dh", "joints"]))
def dh_forward_kinematics(dh, joints):
    require(len(dh) == len(joints), "invalid_args", "joints must have one value per DH row")
    m = mat_identity()
    origins = [[0.0, 0.0, 0.0]]
    for row, q in zip(dh, joints):
        prismatic = row.get("type", "revolute") == "prismatic"
        theta = row.get("theta_offset", 0.0) + (0.0 if prismatic else q)
        d = row["d"] + (q if prismatic else 0.0)
        ct, st, ca, sa = math.cos(theta), math.sin(theta), math.cos(row["alpha"]), math.sin(row["alpha"])
        a = row["a"]
        m = mat_mul(m, [[ct, -st * ca, st * sa, a * ct], [st, ct * ca, -ct * sa, a * st],
                        [0.0, sa, ca, d], [0.0, 0.0, 0.0, 1.0]])
        origins.append([m[0][3], m[1][3], m[2][3]])
    return {**mat_to_pose(m), "frame_origins": origins}


@skill("planar_2link_ik", category="kinematics",
       description="Analytic inverse kinematics for a planar two-link arm. Returns both elbow solutions; "
                   "fails with 'unreachable' outside the annulus |l1-l2| <= r <= l1+l2.",
       params=obj({"x": num("target x, m"), "y": num("target y, m"),
                   "l1": num("first link length, m", exclusiveMinimum=0),
                   "l2": num("second link length, m", exclusiveMinimum=0)}, ["x", "y", "l1", "l2"]))
def planar_2link_ik(x, y, l1, l2):
    d2 = x * x + y * y
    d = math.sqrt(d2)
    require(abs(l1 - l2) - 1e-12 <= d <= l1 + l2 + 1e-12, "unreachable",
            f"target at {d:.6f} m is outside the reachable annulus [{abs(l1 - l2):.6f}, {l1 + l2:.6f}]")
    c2 = clamp((d2 - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1.0, 1.0)
    out = {}
    for name, sign in (("elbow_up", 1.0), ("elbow_down", -1.0)):
        q2 = sign * math.acos(c2)
        q1 = math.atan2(y, x) - math.atan2(l2 * math.sin(q2), l1 + l2 * math.cos(q2))
        out[name] = [q1, q2]
    return out


def _geom(geometry):
    g = dict(SO101)
    g.update(geometry or {})
    return g


def so101_fk_core(joints, g):
    pan, lift, elbow, wrist = joints[0], joints[1], joints[2], joints[3]
    a1, a2, a3 = lift, lift + elbow, lift + elbow + wrist
    r = g["l1"] * math.cos(a1) + g["l2"] * math.cos(a2) + g["l3"] * math.cos(a3)
    h = g["h0"] + g["l1"] * math.sin(a1) + g["l2"] * math.sin(a2) + g["l3"] * math.sin(a3)
    return [r * math.cos(pan), r * math.sin(pan), h], a3


def so101_ik_core(tip, g, pitch=-math.pi / 2, elbow="up", wrist_roll=0.0):
    x, y, z = tip
    r = math.hypot(x, y)
    pan = math.atan2(y, x) if r > 1e-9 else 0.0
    wr = r - g["l3"] * math.cos(pitch)
    wh = z - g["h0"] - g["l3"] * math.sin(pitch)
    d2 = wr * wr + wh * wh
    d = math.sqrt(d2)
    l1, l2 = g["l1"], g["l2"]
    require(abs(l1 - l2) <= d <= l1 + l2, "unreachable",
            f"tip [{x:.4f}, {y:.4f}, {z:.4f}] is out of reach (wrist distance {d:.4f} m, "
            f"reach {abs(l1 - l2):.4f}..{l1 + l2:.4f} m)")
    c2 = clamp((d2 - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1.0, 1.0)
    e = -math.acos(c2) if elbow == "up" else math.acos(c2)
    lift = math.atan2(wh, wr) - math.atan2(l2 * math.sin(e), l1 + l2 * math.cos(e))
    wrist = pitch - lift - e
    return [pan, lift, e, wrist, wrist_roll]


def limit_violations(joints):
    bad = []
    for name, q in zip(SO101_JOINTS, joints):
        lo, hi = SO101_LIMITS[name]
        if q < lo or q > hi:
            bad.append({"joint": name, "value": q, "limits": [lo, hi]})
    return bad


@skill("so101_forward_kinematics", category="kinematics", embodiments=("so101", "so100"),
       description="SO-101 arm forward kinematics: joint angles [shoulder_pan, shoulder_lift, elbow_flex, "
                   "wrist_flex, wrist_roll] (rad) -> gripper tip position (m, z up, base at origin) and tool pitch.",
       params=obj({"joints": nums("5 joint angles, rad", 5, 5), "geometry": GEOMETRY}, ["joints"]),
       examples=({"joints": [0, 0.3, -0.9, -0.97, 0]},))
def so101_forward_kinematics(joints, geometry=None):
    tip, pitch = so101_fk_core(joints, _geom(geometry))
    return {"tip": tip, "tool_pitch": pitch, "joint_names": SO101_JOINTS, "limit_violations": limit_violations(joints)}


@skill("so101_inverse_kinematics", category="kinematics", embodiments=("so101", "so100"),
       description="SO-101 arm closed-form inverse kinematics: gripper tip position (m) and tool pitch "
                   "(default -pi/2, pointing straight down) -> 5 joint angles. Fails with 'unreachable' or "
                   "'joint_limit' instead of returning a pose the arm cannot reach.",
       params=obj({"tip": {"type": "array", "items": {"type": "number"}, "minItems": 3, "maxItems": 3,
                           "description": "target gripper tip [x, y, z] in meters, base frame, z up"},
                   "tool_pitch": num("tool pitch, rad; -pi/2 points down", default=-math.pi / 2),
                   "elbow": {"type": "string", "enum": ["up", "down"], "default": "up"},
                   "wrist_roll": num("wrist roll, rad", default=0.0),
                   "enforce_limits": {"type": "boolean", "default": True}, "geometry": GEOMETRY}, ["tip"]),
       examples=({"tip": [0.2, 0.0, 0.05]},))
def so101_inverse_kinematics(tip, tool_pitch, elbow, wrist_roll, enforce_limits, geometry=None):
    g = _geom(geometry)
    q = so101_ik_core(tip, g, tool_pitch, elbow, wrist_roll)
    bad = limit_violations(q)
    require(not (enforce_limits and bad), "joint_limit",
            "solution exceeds joint limits: " + ", ".join(b["joint"] for b in bad))
    check, _ = so101_fk_core(q, g)
    err = math.sqrt(sum((a - b) ** 2 for a, b in zip(check, tip)))
    return {"joints": q, "joint_names": SO101_JOINTS, "fk_error_m": err, "limit_violations": bad}

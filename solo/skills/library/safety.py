"""Safety checks and the stop action. These never move the robot; they decide whether it may."""

from __future__ import annotations

import math

from ..core import skill
from ..mathx import num, nums, obj

SPHERE = {"type": "object", "additionalProperties": False, "required": ["center", "radius"],
          "properties": {"name": {"type": "string", "maxLength": 128}, "center": nums("[x, y, z], m", 3, 3),
                         "radius": num("m", minimum=0)}}


@skill("emergency_stop", category="safety",
       description="The fail-safe: stop all motion and hold position. Takes no decisions and cannot fail. "
                   "This is what solo-router's safety-controller returns.",
       params=obj({"reason": {"type": "string", "maxLength": 500, "default": "stop requested"}}))
def emergency_stop(reason):
    return {"action": {"type": "stop", "hold_position": True, "reason": reason}}


@skill("workspace_check", category="safety",
       description="Check that every point lies inside an axis-aligned workspace box shrunk by a margin. "
                   "Returns the indices and per-axis violations of points outside.",
       params=obj({"points": {"type": "array", "items": nums("[x, y, z]", 3, 3), "minItems": 1, "maxItems": 20000},
                   "min": nums("box minimum [x, y, z], m", 3, 3), "max": nums("box maximum [x, y, z], m", 3, 3),
                   "margin": num("m", minimum=0, default=0.0)}, ["points", "min", "max"]))
def workspace_check(points, min, max, margin):  # noqa: A002 - names match the schema
    lo = [v + margin for v in min]
    hi = [v - margin for v in max]
    outside = []
    for i, p in enumerate(points):
        viol = [p[k] - hi[k] if p[k] > hi[k] else p[k] - lo[k] if p[k] < lo[k] else 0.0 for k in range(3)]
        if any(viol):
            outside.append({"index": i, "violation": viol})
    return {"ok": not outside, "outside": outside, "checked": len(points)}


@skill("sphere_collision_check", category="safety",
       description="Sphere-swept collision check between robot spheres and obstacle spheres. Returns every pair "
                   "closer than the safety distance and the minimum clearance.",
       params=obj({"robot": {"type": "array", "items": SPHERE, "minItems": 1, "maxItems": 256},
                   "obstacles": {"type": "array", "items": SPHERE, "maxItems": 4096},
                   "safety_distance": num("m", minimum=0, default=0.01)}, ["robot", "obstacles"]))
def sphere_collision_check(robot, obstacles, safety_distance):
    hits, min_clear, closest = [], math.inf, None
    for i, a in enumerate(robot):
        for j, b in enumerate(obstacles):
            d = math.sqrt(sum((p - q) ** 2 for p, q in zip(a["center"], b["center"])))
            clear = d - a["radius"] - b["radius"]
            if clear < min_clear:
                min_clear, closest = clear, [i, j]
            if clear < safety_distance:
                hits.append({"robot": a.get("name", i), "obstacle": b.get("name", j), "clearance": clear})
    return {"ok": not hits, "collisions": hits,
            "min_clearance": None if closest is None else min_clear, "closest_pair": closest}


@skill("apply_guardrails", category="safety",
       description="Enforce solo-router guardrails on a commanded motion: scale a Cartesian velocity to "
                   "max_speed_mps and a commanded force to max_force_n, keeping direction. Returns what was "
                   "limited so the caller can log it.",
       params=obj({"velocity": nums("commanded Cartesian velocity [vx, vy, vz], m/s", 3, 3),
                   "force": nums("commanded force [fx, fy, fz], N", 3, 3),
                   "guardrails": {"type": "object", "description": "solo-router guardrails object",
                                  "properties": {"max_speed_mps": num("m/s", exclusiveMinimum=0),
                                                 "max_force_n": num("N", exclusiveMinimum=0)},
                                  "additionalProperties": True}}, ["guardrails"]))
def apply_guardrails(guardrails, velocity=None, force=None):
    out, limited = {}, []
    for key, vec_, cap in (("velocity", velocity, guardrails.get("max_speed_mps")),
                           ("force", force, guardrails.get("max_force_n"))):
        if vec_ is None:
            continue
        n = math.sqrt(sum(c * c for c in vec_))
        k = 1.0
        if isinstance(cap, (int, float)) and not isinstance(cap, bool) and n > cap:
            k = cap / n
            limited.append(key)
        out[key] = [c * k for c in vec_]
        out[key + "_scale"] = k
    out["limited"] = limited
    return out

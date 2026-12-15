"""Analytic grasp synthesis for boxes and cylinders on a table. No sampling, no learned scorer."""

from __future__ import annotations

import math

from ..core import skill
from ..mathx import num, nums, obj, require, wrap_angle


@skill("top_down_grasp", category="grasp",
       description="Top-down parallel-jaw grasp for a box or cylinder resting on a surface: chooses the jaw "
                   "direction across the narrower side, the opening width with clearance, and returns pre-grasp, "
                   "grasp and lift positions. Fails with 'too_wide' if the gripper cannot open far enough.",
       params=obj({"center": nums("object centre [x, y, z], m", 3, 3),
                   "size": nums("box [length_x, width_y, height_z] in its own frame, or cylinder [diameter, "
                                "diameter, height], m", 3, 3),
                   "yaw": num("object yaw about z, rad", default=0.0),
                   "max_opening": num("gripper max jaw opening, m", exclusiveMinimum=0, default=0.046),
                   "clearance": num("extra opening on each side, m", minimum=0, default=0.004),
                   "grasp_depth": num("how far below the top to close the fingers, m", minimum=0, default=0.012),
                   "approach_height": num("pre-grasp height above the top, m", exclusiveMinimum=0, default=0.06),
                   "lift_height": num("lift height above the grasp, m", exclusiveMinimum=0, default=0.08)},
                  ["center", "size"]),
       examples=({"center": [0.2, 0.05, 0.0125], "size": [0.025, 0.025, 0.025]},))
def top_down_grasp(center, size, yaw, max_opening, clearance, grasp_depth, approach_height, lift_height):
    sx, sy, sz = size
    require(sx > 0 and sy > 0 and sz > 0, "invalid_args", "size components must be positive")
    # Jaws close along the object's narrower horizontal axis. Ties go to the x axis.
    if sx <= sy:
        width, jaw_yaw = sx, yaw
    else:
        width, jaw_yaw = sy, yaw + math.pi / 2
    # A parallel gripper is symmetric under a half turn; keep yaw in [-pi/2, pi/2).
    jaw_yaw = wrap_angle(2 * jaw_yaw) / 2
    opening = width + 2 * clearance
    require(opening <= max_opening, "too_wide",
            f"object needs {opening:.4f} m of opening, gripper has {max_opening:.4f} m")
    top = center[2] + sz / 2
    z = max(top - min(grasp_depth, sz * 0.8), center[2] - sz / 2 + 0.002)
    grasp = [center[0], center[1], z]
    return {"pregrasp": [grasp[0], grasp[1], top + approach_height], "grasp": grasp,
            "lift": [grasp[0], grasp[1], z + lift_height], "jaw_yaw": jaw_yaw,
            "open_width": min(max_opening, opening + 2 * clearance), "close_width": max(width - 0.001, 0.0),
            "object_width": width}


@skill("place_pose", category="grasp",
       description="Where to release a held object so it rests on a surface or inside a container: the release "
                   "point above the target, the approach point, and the retreat point.",
       params=obj({"target": nums("target [x, y, z] (surface point or container floor centre), m", 3, 3),
                   "held_height": num("height of the held object, m", exclusiveMinimum=0),
                   "drop_height": num("gap between object bottom and target at release, m", minimum=0,
                                      default=0.005),
                   "approach_height": num("m", exclusiveMinimum=0, default=0.06)},
                  ["target", "held_height"]))
def place_pose(target, held_height, drop_height, approach_height):
    release_z = target[2] + drop_height + held_height / 2
    return {"approach": [target[0], target[1], release_z + approach_height],
            "release": [target[0], target[1], release_z],
            "retreat": [target[0], target[1], release_z + approach_height]}

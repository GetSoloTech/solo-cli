"""Frames, rotations and cameras."""

from __future__ import annotations

import math

from ..core import skill
from ..mathx import (mat_apply, mat_inverse_rigid, mat_mul, mat_to_pose, num, obj, pose_to_mat, quat_to_rot,
                     require, rot_to_quat, vec)

POSE = {"type": "object", "additionalProperties": False, "required": ["position", "quaternion"],
        "properties": {"position": vec(3, "x, y, z in meters"),
                       "quaternion": vec(4, "rotation as [x, y, z, w]")}}

INTRINSICS = {"type": "object", "additionalProperties": False, "required": ["fx", "fy", "cx", "cy"],
              "properties": {"fx": num("focal length x, px", exclusiveMinimum=0),
                             "fy": num("focal length y, px", exclusiveMinimum=0),
                             "cx": num("principal point x, px"), "cy": num("principal point y, px")}}


@skill("euler_to_quat", category="geometry",
       description="Convert roll, pitch, yaw (radians, extrinsic XYZ / intrinsic ZYX) to a quaternion [x, y, z, w].",
       params=obj({"roll": num("rotation about x, rad"), "pitch": num("rotation about y, rad"),
                   "yaw": num("rotation about z, rad")}, ["roll", "pitch", "yaw"]),
       examples=({"roll": 0, "pitch": 0, "yaw": 1.5707963268},))
def euler_to_quat(roll, pitch, yaw):
    cr, sr = math.cos(roll / 2), math.sin(roll / 2)
    cp, sp = math.cos(pitch / 2), math.sin(pitch / 2)
    cy, sy = math.cos(yaw / 2), math.sin(yaw / 2)
    q = [sr * cp * cy - cr * sp * sy, cr * sp * cy + sr * cp * sy, cr * cp * sy - sr * sp * cy,
         cr * cp * cy + sr * sp * sy]
    if q[3] < 0:
        q = [-c for c in q]
    return {"quaternion": q}


@skill("quat_to_euler", category="geometry",
       description="Convert a quaternion [x, y, z, w] to roll, pitch, yaw in radians (ZYX convention).",
       params=obj({"quaternion": vec(4, "rotation as [x, y, z, w]")}, ["quaternion"]))
def quat_to_euler(quaternion):
    r = quat_to_rot(quaternion)
    pitch = math.asin(max(-1.0, min(1.0, -r[2][0])))
    if abs(r[2][0]) < 1 - 1e-12:
        roll, yaw = math.atan2(r[2][1], r[2][2]), math.atan2(r[1][0], r[0][0])
    else:  # gimbal lock: put all of the rotation in yaw
        roll, yaw = 0.0, math.atan2(-r[0][1], r[1][1])
    return {"roll": roll, "pitch": pitch, "yaw": yaw, "gimbal_lock": abs(r[2][0]) >= 1 - 1e-12}


@skill("compose_poses", category="geometry",
       description="Chain rigid transforms: returns T = poses[0] * poses[1] * ... (e.g. world_T_base, base_T_cam).",
       params=obj({"poses": {"type": "array", "items": POSE, "minItems": 1, "maxItems": 32,
                             "description": "poses to multiply, left to right"}}, ["poses"]))
def compose_poses(poses):
    m = pose_to_mat(poses[0]["position"], poses[0]["quaternion"])
    for p in poses[1:]:
        m = mat_mul(m, pose_to_mat(p["position"], p["quaternion"]))
    return mat_to_pose(m)


@skill("invert_pose", category="geometry", description="Invert a rigid transform (a_T_b -> b_T_a).",
       params=obj({"pose": POSE}, ["pose"]))
def invert_pose(pose):
    return mat_to_pose(mat_inverse_rigid(pose_to_mat(pose["position"], pose["quaternion"])))


@skill("transform_points", category="geometry",
       description="Express points given in frame B in frame A, using the pose a_T_b.",
       params=obj({"pose": POSE, "points": {"type": "array", "items": vec(3, "point"), "minItems": 1,
                                            "maxItems": 4096}}, ["pose", "points"]))
def transform_points(pose, points):
    m = pose_to_mat(pose["position"], pose["quaternion"])
    return {"points": [mat_apply(m, p) for p in points]}


@skill("deproject_pixel", category="geometry",
       description="Pinhole camera: pixel (u, v) plus metric depth -> 3D point in the camera frame "
                   "(x right, y down, z forward). Optionally transform to the world with cam_pose.",
       params=obj({"u": num("pixel column"), "v": num("pixel row"),
                   "depth": num("depth along the optical axis, m", exclusiveMinimum=0),
                   "intrinsics": INTRINSICS, "cam_pose": {**POSE, "description": "world_T_camera (optional)"}},
                  ["u", "v", "depth", "intrinsics"]),
       examples=({"u": 320, "v": 240, "depth": 0.5, "intrinsics": {"fx": 600, "fy": 600, "cx": 320, "cy": 240}},))
def deproject_pixel(u, v, depth, intrinsics, cam_pose=None):
    k = intrinsics
    p = [(u - k["cx"]) * depth / k["fx"], (v - k["cy"]) * depth / k["fy"], depth]
    out = {"point_camera": p}
    if cam_pose is not None:
        out["point_world"] = mat_apply(pose_to_mat(cam_pose["position"], cam_pose["quaternion"]), p)
    return out


@skill("project_point", category="geometry",
       description="Pinhole camera: 3D point in the camera frame -> pixel (u, v). Reports whether it is in front "
                   "of the camera and inside the image.",
       params=obj({"point": vec(3, "point in camera frame, m"), "intrinsics": INTRINSICS,
                   "width": {"type": "integer", "minimum": 1, "description": "image width, px"},
                   "height": {"type": "integer", "minimum": 1, "description": "image height, px"}},
                  ["point", "intrinsics"]))
def project_point(point, intrinsics, width=None, height=None):
    x, y, z = point
    require(z > 1e-9, "behind_camera", "point is not in front of the camera (z <= 0)")
    u = intrinsics["fx"] * x / z + intrinsics["cx"]
    v = intrinsics["fy"] * y / z + intrinsics["cy"]
    inside = None
    if width is not None and height is not None:
        inside = 0 <= u < width and 0 <= v < height
    return {"u": u, "v": v, "in_image": inside}


@skill("bbox_ground_point", category="geometry",
       description="Ray-cast the bottom-centre of a 2D detection box onto a horizontal plane (e.g. the table) to get "
                   "the object's 3D position. Deterministic replacement for a learned depth estimate.",
       params=obj({"bbox": vec(4, "[x_min, y_min, x_max, y_max] in pixels"), "intrinsics": INTRINSICS,
                   "cam_pose": {**POSE, "description": "world_T_camera, camera axes x right, y down, z forward"},
                   "plane_z": num("height of the support plane in the world frame, m", default=0.0),
                   "anchor": {"type": "string", "enum": ["bottom_center", "center"], "default": "bottom_center"}},
                  ["bbox", "intrinsics", "cam_pose"]))
def bbox_ground_point(bbox, intrinsics, cam_pose, plane_z, anchor):
    x0, y0, x1, y1 = bbox
    require(x1 > x0 and y1 > y0, "invalid_args", "bbox must have x_max > x_min and y_max > y_min")
    u = (x0 + x1) / 2
    v = y1 if anchor == "bottom_center" else (y0 + y1) / 2
    d_cam = [(u - intrinsics["cx"]) / intrinsics["fx"], (v - intrinsics["cy"]) / intrinsics["fy"], 1.0]
    r = quat_to_rot(cam_pose["quaternion"])
    d = [r[i][0] * d_cam[0] + r[i][1] * d_cam[1] + r[i][2] * d_cam[2] for i in range(3)]
    o = cam_pose["position"]
    require(abs(d[2]) > 1e-12, "no_intersection", "ray is parallel to the plane")
    t = (plane_z - o[2]) / d[2]
    require(t > 0, "no_intersection", "plane is behind the camera along this ray")
    return {"point": [o[0] + t * d[0], o[1] + t * d[1], plane_z], "range": t * math.sqrt(sum(c * c for c in d)),
            "pixel": [u, v]}


__all__ = ["POSE", "INTRINSICS", "rot_to_quat"]

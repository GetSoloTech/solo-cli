"""Feedback control and mobile-base kinematics. Controller state is passed in and returned, never kept."""

from __future__ import annotations

import math

from ..core import skill
from ..mathx import clamp, num, nums, obj, require, wrap_angle

PID_STATE = {"type": "object", "additionalProperties": False,
             "properties": {"integral": {"type": "number"}, "prev_error": {"type": "number"}},
             "description": "state returned by the previous call; omit on the first step"}

POSE2D = nums("[x, y, theta] in m, m, rad", 3, 3)


@skill("pid_step", category="control",
       description="One step of a PID controller (derivative on error) with integral anti-windup and output "
                   "clamping. Pass the returned state into the next call.",
       params=obj({"setpoint": num("target"), "measurement": num("measured value"),
                   "dt": num("seconds since last step", exclusiveMinimum=0),
                   "kp": num("proportional gain", default=1.0), "ki": num("integral gain", default=0.0),
                   "kd": num("derivative gain", default=0.0),
                   "output_limit": num("|output| limit", exclusiveMinimum=0, default=1e9),
                   "integral_limit": num("|integral| limit", exclusiveMinimum=0, default=1e9),
                   "state": PID_STATE}, ["setpoint", "measurement", "dt"]),
       examples=({"setpoint": 1.0, "measurement": 0.2, "dt": 0.02, "kp": 2.0, "ki": 0.5, "kd": 0.01},))
def pid_step(setpoint, measurement, dt, kp, ki, kd, output_limit, integral_limit, state=None):
    state = state or {}
    error = setpoint - measurement
    integral = clamp(state.get("integral", 0.0) + error * dt, -integral_limit, integral_limit)
    prev = state.get("prev_error")
    derivative = 0.0 if prev is None else (error - prev) / dt
    raw = kp * error + ki * integral + kd * derivative
    out = clamp(raw, -output_limit, output_limit)
    if out != raw and ki != 0:  # anti-windup: do not integrate while saturated
        integral = state.get("integral", 0.0)
    return {"output": out, "error": error, "saturated": out != raw,
            "state": {"integral": integral, "prev_error": error}}


@skill("diff_drive_wheel_speeds", category="control",
       description="Differential-drive inverse kinematics: body twist (v, omega) -> left/right wheel angular "
                   "speeds. If a wheel limit is given, both wheels are scaled together so the path curvature "
                   "is preserved.",
       params=obj({"v": num("forward speed, m/s"), "omega": num("yaw rate, rad/s"),
                   "wheel_radius": num("m", exclusiveMinimum=0), "track_width": num("wheel separation, m",
                                                                                     exclusiveMinimum=0),
                   "max_wheel_speed": num("rad/s", exclusiveMinimum=0)},
                  ["v", "omega", "wheel_radius", "track_width"]),
       embodiments=("amr", "mobile_manipulator", "lekiwi"))
def diff_drive_wheel_speeds(v, omega, wheel_radius, track_width, max_wheel_speed=None):
    left = (v - omega * track_width / 2) / wheel_radius
    right = (v + omega * track_width / 2) / wheel_radius
    k = 1.0
    if max_wheel_speed is not None:
        peak = max(abs(left), abs(right))
        if peak > max_wheel_speed:
            k = max_wheel_speed / peak
    return {"left": left * k, "right": right * k, "scale": k,
            "v": v * k, "omega": omega * k}


@skill("diff_drive_odometry", category="control",
       description="Integrate wheel encoder increments into a new 2D pose using the exact arc model.",
       params=obj({"pose": POSE2D, "d_left": num("left wheel travel since last step, m"),
                   "d_right": num("right wheel travel since last step, m"),
                   "track_width": num("wheel separation, m", exclusiveMinimum=0)},
                  ["pose", "d_left", "d_right", "track_width"]),
       embodiments=("amr", "mobile_manipulator", "lekiwi"))
def diff_drive_odometry(pose, d_left, d_right, track_width):
    x, y, th = pose
    ds = (d_left + d_right) / 2
    dth = (d_right - d_left) / track_width
    if abs(dth) < 1e-12:
        x += ds * math.cos(th)
        y += ds * math.sin(th)
    else:
        r = ds / dth
        x += r * (math.sin(th + dth) - math.sin(th))
        y -= r * (math.cos(th + dth) - math.cos(th))
    return {"pose": [x, y, wrap_angle(th + dth)], "distance": ds, "rotation": dth}


@skill("pure_pursuit", category="control",
       description="Pure-pursuit path tracking for a wheeled robot: current pose and a polyline path -> "
                   "lookahead point, curvature and the (v, omega) command. Reports when the goal is reached.",
       params=obj({"pose": POSE2D, "path": {"type": "array", "items": nums("[x, y]", 2, 2), "minItems": 1,
                                            "maxItems": 10000},
                   "lookahead": num("lookahead distance, m", exclusiveMinimum=0, default=0.3),
                   "speed": num("cruise speed, m/s", exclusiveMinimum=0, default=0.3),
                   "goal_tolerance": num("m", exclusiveMinimum=0, default=0.05),
                   "max_omega": num("rad/s", exclusiveMinimum=0, default=2.0)}, ["pose", "path"]),
       embodiments=("amr", "mobile_manipulator", "quadruped", "humanoid", "lekiwi"))
def pure_pursuit(pose, path, lookahead, speed, goal_tolerance, max_omega):
    x, y, th = pose
    goal = path[-1]
    if math.hypot(goal[0] - x, goal[1] - y) <= goal_tolerance:
        return {"v": 0.0, "omega": 0.0, "curvature": 0.0, "target": goal, "target_index": len(path) - 1,
                "reached": True}
    # Closest path vertex, then walk forward to the first point at least `lookahead` away.
    dists = [math.hypot(px - x, py - y) for px, py in path]
    start = dists.index(min(dists))
    idx = len(path) - 1
    for i in range(start, len(path)):
        if dists[i] >= lookahead:
            idx = i
            break
    tx, ty = path[idx]
    dx, dy = tx - x, ty - y
    local_y = -math.sin(th) * dx + math.cos(th) * dy
    l2 = dx * dx + dy * dy
    require(l2 > 0, "degenerate", "lookahead point coincides with the robot")
    curvature = 2 * local_y / l2
    v = speed
    omega = v * curvature
    if abs(omega) > max_omega:
        v = v * max_omega / abs(omega)
        omega = math.copysign(max_omega, omega)
    return {"v": v, "omega": omega, "curvature": curvature, "target": [tx, ty], "target_index": idx,
            "reached": False}

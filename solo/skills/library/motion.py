"""Time-parameterized motion. Every trajectory is sampled on a fixed grid with a hard sample cap."""

from __future__ import annotations

import math

from ..core import skill
from ..mathx import num, nums, obj, require

MAX_SAMPLES = 20000


def trapezoid(distance, v_max, a_max):
    """Return (t_accel, t_cruise, v_peak) for a rest-to-rest move of |distance|."""
    dist = abs(distance)
    if dist == 0:
        return 0.0, 0.0, 0.0
    t_a = v_max / a_max
    d_a = 0.5 * a_max * t_a * t_a
    if 2 * d_a >= dist:  # triangular: never reaches v_max
        t_a = math.sqrt(dist / a_max)
        return t_a, 0.0, a_max * t_a
    return t_a, (dist - 2 * d_a) / v_max, v_max


def trapezoid_at(t, distance, t_a, t_c, v_p):
    """Position and velocity along a trapezoid move at time t (signed by distance)."""
    s = 1.0 if distance >= 0 else -1.0
    if v_p == 0:
        return 0.0, 0.0
    a = v_p / t_a if t_a > 0 else 0.0
    total = 2 * t_a + t_c
    t = min(max(t, 0.0), total)
    if t < t_a:
        return s * 0.5 * a * t * t, s * a * t
    if t < t_a + t_c:
        return s * (0.5 * a * t_a * t_a + v_p * (t - t_a)), s * v_p
    td = total - t
    return s * (abs(distance) - 0.5 * a * td * td), s * a * td


def sample_times(duration, hz):
    n = int(math.floor(duration * hz + 1e-9))
    require(n + 2 <= MAX_SAMPLES, "too_many_samples",
            f"{n + 2} samples exceeds the cap of {MAX_SAMPLES}; lower hz or shorten the move")
    times = [i / hz for i in range(n + 1)]
    if duration - times[-1] > 1e-9:
        times.append(duration)
    return times


@skill("trapezoidal_profile", category="motion",
       description="Rest-to-rest trapezoidal velocity profile for one axis. Returns duration, peak velocity and, "
                   "if hz is given, sampled positions and velocities.",
       params=obj({"distance": num("signed travel, m or rad"),
                   "v_max": num("velocity limit", exclusiveMinimum=0),
                   "a_max": num("acceleration limit", exclusiveMinimum=0),
                   "hz": num("sample rate; omit for timing only", exclusiveMinimum=0, maximum=10000)},
                  ["distance", "v_max", "a_max"]))
def trapezoidal_profile(distance, v_max, a_max, hz=None):
    t_a, t_c, v_p = trapezoid(distance, v_max, a_max)
    out = {"duration": 2 * t_a + t_c, "t_accel": t_a, "t_cruise": t_c, "v_peak": v_p,
           "shape": "triangular" if t_c == 0 and v_p < v_max else "trapezoidal"}
    if hz is not None:
        ts = sample_times(out["duration"], hz)
        pv = [trapezoid_at(t, distance, t_a, t_c, v_p) for t in ts]
        out.update(t=ts, position=[p for p, _ in pv], velocity=[v for _, v in pv])
    return out


@skill("joint_trajectory", category="motion",
       description="Synchronized multi-joint trapezoidal trajectory from start to goal: every joint starts and "
                   "stops together, timed by the slowest joint under its velocity and acceleration limits.",
       params=obj({"start": nums("start joint values", max_items=32), "goal": nums("goal joint values", max_items=32),
                   "v_max": nums("per-joint velocity limits (or one value for all)", max_items=32),
                   "a_max": nums("per-joint acceleration limits (or one value for all)", max_items=32),
                   "hz": num("sample rate, Hz", exclusiveMinimum=0, maximum=10000, default=50)},
                  ["start", "goal", "v_max", "a_max"]),
       examples=({"start": [0, 0], "goal": [1.0, -0.5], "v_max": [1.0], "a_max": [2.0], "hz": 10},))
def joint_trajectory(start, goal, v_max, a_max, hz):
    n = len(start)
    require(len(goal) == n, "invalid_args", "start and goal must have the same length")
    vm = v_max * n if len(v_max) == 1 else v_max
    am = a_max * n if len(a_max) == 1 else a_max
    require(len(vm) == n and len(am) == n, "invalid_args", "v_max and a_max need 1 or len(start) values")
    require(all(v > 0 for v in vm) and all(a > 0 for a in am), "invalid_args", "limits must be positive")
    deltas = [g - s for s, g in zip(start, goal)]
    # Duration of each joint alone; the slowest sets the shared duration.
    durations = []
    for d, v, a in zip(deltas, vm, am):
        t_a, t_c, _ = trapezoid(d, v, a)
        durations.append(2 * t_a + t_c)
    total = max(durations) if durations else 0.0
    if total == 0:
        return {"duration": 0.0, "t": [0.0], "positions": [list(start)], "velocities": [[0.0] * n],
                "limiting_joint": None}
    lead = durations.index(total)
    # Stretch every joint onto the same normalized profile shape as the limiting joint.
    t_a, t_c, v_p = trapezoid(deltas[lead], vm[lead], am[lead])
    ts = sample_times(total, hz)
    positions, velocities = [], []
    for t in ts:
        s, sd = trapezoid_at(t, abs(deltas[lead]), t_a, t_c, v_p)
        frac, dfrac = s / abs(deltas[lead]), sd / abs(deltas[lead])
        positions.append([s0 + d * frac for s0, d in zip(start, deltas)])
        velocities.append([d * dfrac for d in deltas])
    positions[-1] = list(goal)
    return {"duration": total, "t": ts, "positions": positions, "velocities": velocities, "limiting_joint": lead}


@skill("min_jerk_trajectory", category="motion",
       description="Minimum-jerk (quintic) rest-to-rest trajectory between two points of any dimension over a "
                   "fixed duration. Smooth enough to send straight to position-controlled servos.",
       params=obj({"start": nums("start point", max_items=32), "goal": nums("goal point", max_items=32),
                   "duration": num("seconds", exclusiveMinimum=0, maximum=600),
                   "hz": num("sample rate, Hz", exclusiveMinimum=0, maximum=10000, default=50)},
                  ["start", "goal", "duration"]))
def min_jerk_trajectory(start, goal, duration, hz):
    require(len(start) == len(goal), "invalid_args", "start and goal must have the same length")
    ts = sample_times(duration, hz)
    pos, vel = [], []
    for t in ts:
        tau = min(t / duration, 1.0)
        s = 10 * tau ** 3 - 15 * tau ** 4 + 6 * tau ** 5
        ds = (30 * tau ** 2 - 60 * tau ** 3 + 30 * tau ** 4) / duration
        pos.append([a + (b - a) * s for a, b in zip(start, goal)])
        vel.append([(b - a) * ds for a, b in zip(start, goal)])
    peak = max((abs(b - a) for a, b in zip(start, goal)), default=0.0) * 1.875 / duration
    return {"t": ts, "positions": pos, "velocities": vel, "peak_speed": peak}


@skill("cartesian_path", category="motion",
       description="Straight-line waypoints between 3D points at a fixed spacing, with the time each segment takes "
                   "at a speed limit. Use it to turn sparse targets into a path a controller can track.",
       params=obj({"waypoints": {"type": "array", "items": nums("[x, y, z]", 3, 3), "minItems": 2, "maxItems": 256},
                   "step": num("max spacing between samples, m", exclusiveMinimum=0, default=0.005),
                   "max_speed": num("speed limit, m/s", exclusiveMinimum=0, default=0.1)}, ["waypoints"]))
def cartesian_path(waypoints, step, max_speed):
    pts = [list(waypoints[0])]
    seg_times = []
    for a, b in zip(waypoints, waypoints[1:]):
        d = math.sqrt(sum((q - p) ** 2 for p, q in zip(a, b)))
        n = max(1, int(math.ceil(d / step - 1e-12)))
        require(len(pts) + n <= MAX_SAMPLES, "too_many_samples", "path too long for this step size")
        for i in range(1, n + 1):
            pts.append([p + (q - p) * i / n for p, q in zip(a, b)])
        seg_times.append(d / max_speed)
    return {"points": pts, "segment_durations": seg_times, "duration": sum(seg_times),
            "length": sum(t * max_speed for t in seg_times)}

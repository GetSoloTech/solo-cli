"""Behaviour: the numbers are right, and failures are explicit."""

import math

import pytest

from solo.skills import REGISTRY, invoke, parse_plan, tools


def ok(name, **args):
    env = invoke(name, args)
    assert env["ok"], env
    return env["result"]


def err(name, **args):
    env = invoke(name, args)
    assert not env["ok"], env
    return env["error"]["code"]


def close(a, b, tol=1e-6):
    if isinstance(a, list):
        return len(a) == len(b) and all(close(x, y, tol) for x, y in zip(a, b))
    return abs(a - b) <= tol


# ------------------------------------------------------------------ registry and schemas


def test_every_skill_is_a_valid_openai_tool():
    ts = tools()
    assert len(ts) == len(REGISTRY)
    for t in ts:
        fn = t["function"]
        assert t["type"] == "function" and fn["name"] and fn["description"]
        assert fn["parameters"]["type"] == "object"


def test_every_example_succeeds():
    for name, spec in REGISTRY.items():
        for ex in spec.examples:
            assert invoke(name, ex)["ok"], name


def test_validation_errors():
    assert err("pid_step", setpoint=1, measurement=0) == "invalid_args"  # missing dt
    assert err("pid_step", setpoint=1, measurement=0, dt=0) == "invalid_args"  # dt must be > 0
    assert err("pid_step", setpoint=1, measurement=0, dt=0.1, bogus=1) == "invalid_args"
    assert err("euler_to_quat", roll=True, pitch=0, yaw=0) == "invalid_args"  # bools are not numbers
    assert invoke("nope", {})["error"]["code"] == "unknown_skill"


# ------------------------------------------------------------------ kinematics


@pytest.mark.parametrize("tip", [[0.2, 0.0, 0.05], [0.15, 0.1, 0.0125], [0.22, -0.05, 0.1], [0.14, 0.0, 0.17]])
def test_so101_ik_fk_roundtrip(tip):
    q = ok("so101_inverse_kinematics", tip=tip)["joints"]
    fk = ok("so101_forward_kinematics", joints=q)
    assert close(fk["tip"], tip, 1e-8)
    assert close(fk["tool_pitch"], -math.pi / 2, 1e-8)


def test_so101_unreachable_is_explicit():
    assert err("so101_inverse_kinematics", tip=[0.6, 0, 0]) == "unreachable"


def test_planar_ik_both_branches_reach_target():
    r = ok("planar_2link_ik", x=0.2, y=0.1, l1=0.116, l2=0.135)
    for q1, q2 in r.values():
        x = 0.116 * math.cos(q1) + 0.135 * math.cos(q1 + q2)
        y = 0.116 * math.sin(q1) + 0.135 * math.sin(q1 + q2)
        assert close([x, y], [0.2, 0.1], 1e-8)


def test_dh_matches_planar_arm():
    r = ok("dh_forward_kinematics", dh=[{"a": 1, "alpha": 0, "d": 0}, {"a": 1, "alpha": 0, "d": 0}],
           joints=[math.pi / 2, -math.pi / 2])
    assert close(r["position"], [1, 1, 0])


# ------------------------------------------------------------------ geometry


def test_euler_quat_roundtrip():
    q = ok("euler_to_quat", roll=0.1, pitch=-0.2, yaw=0.3)["quaternion"]
    e = ok("quat_to_euler", quaternion=q)
    assert close([e["roll"], e["pitch"], e["yaw"]], [0.1, -0.2, 0.3], 1e-8)


def test_pose_inverse_composes_to_identity():
    p = {"position": [1, 2, 3], "quaternion": [0.1, 0.2, 0.3, 0.927]}
    inv = ok("invert_pose", pose=p)
    ident = ok("compose_poses", poses=[p, inv])
    assert close(ident["position"], [0, 0, 0], 1e-8)
    assert close(ident["quaternion"], [0, 0, 0, 1], 1e-8)


def test_deproject_then_project():
    k = {"fx": 600, "fy": 610, "cx": 320, "cy": 240}
    p = ok("deproject_pixel", u=123, v=321, depth=0.7, intrinsics=k)["point_camera"]
    uv = ok("project_point", point=p, intrinsics=k)
    assert close([uv["u"], uv["v"]], [123, 321])


def test_bbox_ground_point_lands_on_plane():
    # Camera 0.5 m above the table, looking straight down (180 deg about x).
    r = ok("bbox_ground_point", bbox=[310, 230, 330, 240], intrinsics={"fx": 500, "fy": 500, "cx": 320, "cy": 240},
           cam_pose={"position": [0.2, 0.0, 0.5], "quaternion": [1, 0, 0, 0]})
    assert close(r["point"], [0.2, 0.0, 0.0])


# ------------------------------------------------------------------ motion


def test_trapezoid_reaches_goal_with_limits():
    r = ok("trapezoidal_profile", distance=1.0, v_max=0.5, a_max=1.0, hz=100)
    assert close(r["position"][-1], 1.0) and close(r["velocity"][-1], 0.0)
    assert max(abs(v) for v in r["velocity"]) <= 0.5 + 1e-9


def test_triangular_profile():
    r = ok("trapezoidal_profile", distance=0.1, v_max=1.0, a_max=1.0)
    assert r["shape"] == "triangular" and close(r["duration"], 2 * math.sqrt(0.1))


def test_joint_trajectory_is_synchronized():
    r = ok("joint_trajectory", start=[0, 0], goal=[1, 0.1], v_max=[1.0], a_max=[1.0], hz=50)
    assert r["positions"][-1] == [1, 0.1] and r["limiting_joint"] == 0
    for p in r["positions"]:  # both joints move along the same normalized profile
        assert close(p[1], p[0] * 0.1, 1e-8)


def test_min_jerk_endpoints():
    r = ok("min_jerk_trajectory", start=[0, 1], goal=[1, 0], duration=2, hz=25)
    assert r["positions"][0] == [0, 1] and close(r["positions"][-1], [1, 0])
    assert close(r["velocities"][0], [0, 0]) and close(r["velocities"][-1], [0, 0])


def test_sample_cap():
    assert err("min_jerk_trajectory", start=[0], goal=[1], duration=600, hz=1000) == "too_many_samples"


# ------------------------------------------------------------------ navigation and control


def test_astar_finds_shortest_path_around_wall():
    r = ok("astar_grid", grid=["......", ".####.", "......"], start=[1, 0], goal=[1, 5], connectivity=4)
    assert r["path"][0] == [1, 0] and r["path"][-1] == [1, 5] and r["cost"] == 7


def test_astar_no_corner_cutting():
    assert err("astar_grid", grid=[".#", "#."], start=[0, 0], goal=[1, 1]) == "no_path"


def test_astar_blocked_goal():
    assert err("astar_grid", grid=["..", ".#"], start=[0, 0], goal=[1, 1]) == "blocked"


def test_diff_drive_roundtrip():
    w = ok("diff_drive_wheel_speeds", v=0.4, omega=0.5, wheel_radius=0.05, track_width=0.3)
    o = ok("diff_drive_odometry", pose=[0, 0, 0], d_left=w["left"] * 0.05 * 0.1, d_right=w["right"] * 0.05 * 0.1,
           track_width=0.3)
    assert close(o["distance"], 0.04) and close(o["rotation"], 0.05)


def test_pid_converges_on_first_order_plant():
    x, state = 0.0, None
    for _ in range(1500):
        r = ok("pid_step", setpoint=1.0, measurement=x, dt=0.01, kp=4, ki=2, **({"state": state} if state else {}))
        state = r["state"]
        x += (r["output"] - x) * 0.05
    assert abs(x - 1.0) < 0.02


def test_pure_pursuit_reaches_goal():
    r = ok("pure_pursuit", pose=[1.0, 1.0, 0], path=[[0, 0], [1.0, 1.0]])
    assert r["reached"] and r["v"] == 0


# ------------------------------------------------------------------ grasp and safety


def test_grasp_closes_across_narrow_side():
    r = ok("top_down_grasp", center=[0.2, 0, 0.02], size=[0.06, 0.03, 0.04])
    assert close(r["jaw_yaw"], -math.pi / 2) and close(r["object_width"], 0.03)
    assert err("top_down_grasp", center=[0, 0, 0], size=[0.1, 0.1, 0.1]) == "too_wide"


def test_guardrails_scale_speed():
    r = ok("apply_guardrails", velocity=[0.6, 0.8, 0], guardrails={"max_speed_mps": 0.25})
    assert close(math.hypot(*r["velocity"][:2]), 0.25) and r["limited"] == ["velocity"]


def test_estop_cannot_fail():
    assert ok("emergency_stop")["action"] == {"type": "stop", "hold_position": True, "reason": "stop requested"}


# ------------------------------------------------------------------ SO-101 task skills and the plan parser

OBJECTS = {"red_cube": [0.2, 0.05, 0.0125], "blue_cube": [0.24, -0.02, 0.0125], "bowl": [0.18, -0.08, 0.0]}
PLAN = "move_above(red_cube)\ngrasp(red_cube)\nlift()\nmove_above(bowl)\nrelease(bowl)\ngo_home()"


def test_red_cube_ends_up_in_bowl():
    r = ok("so101_execute_plan", objects=OBJECTS, plan=PLAN)
    assert r["completed"] and r["state"]["holding"] is None
    cube, bowl = r["objects"]["red_cube"], r["objects"]["bowl"]
    assert math.hypot(cube[0] - bowl[0], cube[1] - bowl[1]) < 1e-9
    assert r["objects"]["blue_cube"] == OBJECTS["blue_cube"]
    assert r["action"]["type"] == "joint_trajectory" and len(r["action"]["points"]) == len(r["waypoints"])


def test_failed_step_holds_instead_of_guessing():
    r = ok("so101_execute_plan", objects=OBJECTS, plan="move_above(green_cube)\ngrasp(green_cube)")
    assert not r["completed"] and r["failed_step"] == 0
    assert r["steps"][0]["error"]["code"] == "unknown_object"
    assert r["action"]["type"] == "hold"


def test_cannot_grasp_twice():
    r = ok("so101_execute_plan", objects=OBJECTS, plan="grasp(red_cube)\ngrasp(blue_cube)")
    assert r["steps"][1]["error"]["code"] == "already_holding"


def test_state_chains_between_single_skill_calls():
    a = ok("grasp", object="red_cube", objects=OBJECTS)
    b = ok("lift", objects=a["objects"], state=a["state"])
    assert b["state"]["holding"] == "red_cube" and b["objects"]["red_cube"][2] == 0.12


def test_dense_waypoints():
    r = ok("move_above", object="red_cube", objects=OBJECTS, hz=50)
    assert len(r["waypoints"]) > 5 and r["waypoints"][-1]["tip"] == [0.2, 0.05, 0.085]


def test_parse_plan_forms():
    text = """Here is the plan:
    1. move_above(Red Cube)
    2. lift()
    astar_grid({"grid": ["..."], "start": [0, 0], "goal": [0, 2]})
    pid_step(setpoint=1, measurement=0.5, dt=0.1)
    teleport(red_cube)
    """
    p = parse_plan(text)
    assert [c["skill"] for c in p["calls"]] == ["move_above", "lift", "astar_grid", "pid_step"]
    assert p["calls"][0]["args"] == {"object": "red_cube"}
    assert p["calls"][3]["args"] == {"setpoint": 1, "measurement": 0.5, "dt": 0.1}
    assert [e["text"] for e in p["errors"]] == ["teleport(red_cube)"]

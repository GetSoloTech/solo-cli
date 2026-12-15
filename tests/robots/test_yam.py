"""I2RT YAM support: config plumbing, driver behaviour against a fake SDK, and (if MuJoCo is installed)
a real teleoperation loop in I2RT's simulator. Skipped when LeRobot isn't installed."""

import sys
import types

import numpy as np
import pytest

pytest.importorskip("lerobot")


# ---------------------------------------------------------------- fake I2RT SDK (no hardware, no MuJoCo)


class FakeArm:
    def __init__(self, channel, gripper_type):
        self.channel = channel
        self.is_leader = "teaching_handle" in gripper_type
        self.q = np.array([0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8])
        self.commands = []
        self.closed = False

    def get_joint_pos(self):
        return self.q.copy()

    def command_joint_pos(self, q):
        q = np.asarray(q, dtype=float)
        self.commands.append(q.copy())
        self.q = q.copy()

    def get_observations(self):
        return {"joint_pos": self.q[:6], "gripper_pos": np.array([0.25])}

    def close(self):
        self.closed = True


@pytest.fixture
def fake_sdk(monkeypatch):
    made = {}

    class ArmType:
        @staticmethod
        def from_string_name(name):
            return name

    def GripperType(name):
        return name

    def get_yam_robot(channel, arm_type, gripper_type, zero_gravity_mode, sim):
        made[channel] = FakeArm(channel, gripper_type)
        return made[channel]

    i2rt = types.ModuleType("i2rt")
    robots = types.ModuleType("i2rt.robots")
    get_robot = types.ModuleType("i2rt.robots.get_robot")
    utils = types.ModuleType("i2rt.robots.utils")
    get_robot.get_yam_robot = get_yam_robot
    utils.ArmType, utils.GripperType = ArmType, GripperType
    for name, mod in {"i2rt": i2rt, "i2rt.robots": robots, "i2rt.robots.get_robot": get_robot,
                      "i2rt.robots.utils": utils}.items():
        monkeypatch.setitem(sys.modules, name, mod)
    # Pretend every CAN interface is up.
    import solo.robots.yam.bi_yam_follower as follower_mod
    import solo.robots.yam.bi_yam_leader as leader_mod
    monkeypatch.setattr(follower_mod, "can_interface_state", lambda ch: "up")
    monkeypatch.setattr(leader_mod, "can_interface_state", lambda ch: "up")
    return made


# ---------------------------------------------------------------- CLI plumbing


def test_robot_type_plumbing():
    from solo.commands.robots.lerobot.config import (
        create_yam_configs, get_robot_config_classes, infer_robot_type_from_id, is_yam_robot)
    from solo.commands.robots.lerobot.utils.helper import ROBOT_TYPE_MENU

    assert is_yam_robot("bi_yam") and not is_yam_robot("bi_so101")
    assert infer_robot_type_from_id("bi_yam_follower") == "bi_yam"
    assert ("Bimanual YAM (I2RT) - CAN bus", "bi_yam") in ROBOT_TYPE_MENU.values()
    leader_cls, follower_cls = get_robot_config_classes("bi_yam")
    leader, follower = create_yam_configs({"left_channel": "can4", "right_leader_channel": "can7"})
    assert isinstance(leader, leader_cls) and isinstance(follower, follower_cls)
    assert follower.type == "bi_yam_follower" and leader.type == "bi_yam_leader"
    assert follower.left_arm.channel == "can4" and follower.right_arm.channel == "can1"
    assert leader.right_arm.channel == "can7" and leader.left_arm.gripper_type == "yam_teaching_handle_v1"


def test_yam_config_defaults_and_saved_merge():
    from solo.commands.robots.lerobot.yam_setup import DEFAULT_YAM_CONFIG, load_yam_config

    assert load_yam_config({}) == DEFAULT_YAM_CONFIG
    saved = load_yam_config({"lerobot": {"yam_config": {"left_channel": "can9"}}})
    assert saved["left_channel"] == "can9" and saved["right_channel"] == "can1"


# ---------------------------------------------------------------- driver behaviour


def test_follower_features_clipping_and_safe_release(fake_sdk):
    from lerobot.robots import make_robot_from_config
    from solo.robots.yam import BiYamFollowerConfig

    robot = make_robot_from_config(BiYamFollowerConfig(id="t", max_relative_target=0.1, return_duration_s=0.5))
    assert len(robot.action_features) == 14
    assert list(robot.action_features)[:7] == [*(f"left_joint_{i}.pos" for i in range(1, 7)), "left_gripper.pos"]
    robot.connect()
    obs = robot.get_observation()
    assert obs["left_joint_1.pos"] == pytest.approx(0.1) and obs["right_gripper.pos"] == pytest.approx(0.8)

    action = {k: obs[k] for k in robot.action_features}
    action["left_joint_1.pos"] += 1.0     # too big a step: clipped to max_relative_target
    action["right_gripper.pos"] = 3.0     # out of range: clipped to 1 (open)
    sent = robot.send_action(action)
    assert sent["left_joint_1.pos"] == pytest.approx(0.2)
    assert sent["right_gripper.pos"] == pytest.approx(1.0)

    robot.disconnect()
    left = fake_sdk["can0"]
    assert left.closed and fake_sdk["can1"].closed
    assert np.allclose(left.commands[-1], [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.8])  # back at the start pose


def test_follower_refuses_when_can_is_down(fake_sdk, monkeypatch):
    import solo.robots.yam.bi_yam_follower as follower_mod
    from solo.robots.yam import BiYamFollowerConfig

    monkeypatch.setattr(follower_mod, "can_interface_state", lambda ch: "down")
    robot = follower_mod.BiYamFollower(BiYamFollowerConfig(id="t"))
    with pytest.raises(ConnectionError, match="ip link set can0 up type can bitrate 1000000"):
        robot.connect()
    assert robot.arms == {}


def test_leader_reads_joints_and_trigger(fake_sdk):
    from lerobot.teleoperators import make_teleoperator_from_config
    from solo.robots.yam import BiYamLeaderConfig

    leader = make_teleoperator_from_config(BiYamLeaderConfig(id="l"))
    leader.connect()
    action = leader.get_action()
    assert len(action) == 14
    assert action["left_joint_6.pos"] == pytest.approx(0.6) and action["right_gripper.pos"] == pytest.approx(0.25)
    leader.disconnect()
    assert fake_sdk["can2"].closed and fake_sdk["can3"].closed


# ---------------------------------------------------------------- real SDK, simulated arms


def test_teleoperate_in_i2rt_simulation():
    pytest.importorskip("mujoco")
    pytest.importorskip("i2rt")
    from lerobot.scripts.lerobot_teleoperate import TeleoperateConfig, teleoperate
    from solo.robots.yam import BiYamFollowerConfig, BiYamLeaderConfig

    teleoperate(TeleoperateConfig(
        teleop=BiYamLeaderConfig(id="l", sim=True),
        robot=BiYamFollowerConfig(id="f", sim=True, return_duration_s=0.5),
        fps=30, teleop_time_s=1, display_data=False))

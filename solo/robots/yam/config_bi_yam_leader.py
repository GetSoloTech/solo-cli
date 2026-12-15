"""Config for two I2RT YAM leader arms with teaching handles, used to teleoperate the followers."""

from __future__ import annotations

from dataclasses import dataclass, field

from lerobot.teleoperators.config import TeleoperatorConfig


@dataclass
class YamLeaderArmConfig:
    channel: str = "can2"
    arm_type: str = "yam"
    # yam_teaching_handle_v1 or yam_teaching_handle_v2; the trigger drives the follower gripper.
    gripper_type: str = "yam_teaching_handle_v1"


@TeleoperatorConfig.register_subclass("bi_yam_leader")
@dataclass
class BiYamLeaderConfig(TeleoperatorConfig):
    left_arm: YamLeaderArmConfig = field(default_factory=lambda: YamLeaderArmConfig(channel="can2"))
    right_arm: YamLeaderArmConfig = field(default_factory=lambda: YamLeaderArmConfig(channel="can3"))
    sim: bool = False

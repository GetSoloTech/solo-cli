"""Config for two I2RT YAM follower arms (each on its own CAN interface)."""

from __future__ import annotations

from dataclasses import dataclass, field

from lerobot.cameras import CameraConfig
from lerobot.robots.config import RobotConfig


@dataclass
class YamArmConfig:
    # CAN interface of this arm, brought up at 1 Mbit/s (e.g. "can0"). EtherCAT channels ("ecat:...") also work.
    channel: str = "can0"
    # I2RT arm variant: yam, yam_pro, yam_ultra, yam_ultra_2 or big_yam.
    arm_type: str = "yam"
    # End effector: linear_4310 (stock), linear_3507, crank_4310 or flexible_4310.
    gripper_type: str = "linear_4310"


@RobotConfig.register_subclass("bi_yam_follower")
@dataclass
class BiYamFollowerConfig(RobotConfig):
    """Bimanual I2RT YAM: 14 absolute targets (left joints 1-6 in rad, left gripper 0-1, then right)."""

    left_arm: YamArmConfig = field(default_factory=lambda: YamArmConfig(channel="can0"))
    right_arm: YamArmConfig = field(default_factory=lambda: YamArmConfig(channel="can1"))
    cameras: dict[str, CameraConfig] = field(default_factory=dict)
    # Largest joint step (rad) accepted per action; bigger jumps are clipped. None disables the limit.
    max_relative_target: float | None = 0.2
    # On disconnect, move back to the pose the arms had at connect before releasing the motors.
    return_to_start: bool = True
    return_duration_s: float = 3.0
    # Run against I2RT's MuJoCo simulation instead of hardware (no CAN needed).
    sim: bool = False

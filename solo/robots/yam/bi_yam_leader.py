"""Two I2RT YAM leader arms with teaching handles, as a LeRobot teleoperator."""

from __future__ import annotations

import logging
from functools import cached_property

import numpy as np

from lerobot.teleoperators.teleoperator import Teleoperator
from lerobot.utils.decorators import check_if_already_connected, check_if_not_connected

from .common import GRIPPER, JOINT_NAMES, NUM_JOINTS, bring_up_command, can_interface_state, load_sdk, motor_features
from .config_bi_yam_leader import BiYamLeaderConfig

logger = logging.getLogger(__name__)

SIDES = ("left", "right")


class BiYamLeader(Teleoperator):
    """Reads both leader arms (gravity-compensated, so they float under your hand).

    Produces the same keys as `BiYamFollower` actions: joints in radians and the teaching-handle
    trigger as the gripper, 0 (squeezed, closed) to 1 (open).
    """

    config_class = BiYamLeaderConfig
    name = "bi_yam_leader"

    def __init__(self, config: BiYamLeaderConfig):
        super().__init__(config)
        self.config = config
        self.arms: dict[str, object] = {}

    @cached_property
    def action_features(self) -> dict[str, type]:
        return {**motor_features("left"), **motor_features("right")}

    @cached_property
    def feedback_features(self) -> dict[str, type]:
        return {}

    @property
    def is_connected(self) -> bool:
        return len(self.arms) == 2

    @check_if_already_connected
    def connect(self, calibrate: bool = True) -> None:
        get_yam_robot, ArmType, GripperType = load_sdk()
        try:
            for side in SIDES:
                cfg = self.config.left_arm if side == "left" else self.config.right_arm
                if not self.config.sim:
                    state = can_interface_state(cfg.channel)
                    if state in ("missing", "down"):
                        raise ConnectionError(
                            f"{side} YAM leader: CAN interface '{cfg.channel}' is {state}. Bring it up with:\n"
                            f"    {bring_up_command(cfg.channel)}"
                        )
                self.arms[side] = get_yam_robot(
                    channel=cfg.channel,
                    arm_type=ArmType.from_string_name(cfg.arm_type),
                    gripper_type=GripperType(cfg.gripper_type),
                    zero_gravity_mode=True,
                    sim=self.config.sim,
                )
        except Exception:
            self.disconnect_arms()
            raise
        logger.info(f"{self} connected.")

    @property
    def is_calibrated(self) -> bool:
        return True

    def calibrate(self) -> None:
        pass

    def configure(self) -> None:
        pass

    @check_if_not_connected
    def get_action(self) -> dict:
        action: dict = {}
        for side, arm in self.arms.items():
            obs = arm.get_observations()
            q = np.asarray(obs["joint_pos"], dtype=float)[:NUM_JOINTS]
            grip = obs.get("gripper_pos")
            grip = float(np.clip(grip[0], 0.0, 1.0)) if grip is not None and len(grip) else 1.0
            for i, name in enumerate(JOINT_NAMES):
                action[f"{side}_{name}.pos"] = float(q[i])
            action[f"{side}_{GRIPPER}.pos"] = grip
        return action

    def send_feedback(self, feedback: dict) -> None:
        raise NotImplementedError

    def disconnect_arms(self) -> None:
        for side in list(self.arms):
            try:
                self.arms[side].close()
            finally:
                del self.arms[side]

    @check_if_not_connected
    def disconnect(self) -> None:
        self.disconnect_arms()
        logger.info(f"{self} disconnected.")

"""Bimanual I2RT YAM follower for LeRobot (teleoperation, recording, replay and policy inference)."""

from __future__ import annotations

import logging
import time
from functools import cached_property

import numpy as np

from lerobot.cameras.utils import make_cameras_from_configs
from lerobot.robots.robot import Robot
from lerobot.utils.decorators import check_if_already_connected, check_if_not_connected

from .common import GRIPPER, JOINT_NAMES, NUM_JOINTS, can_interface_state, bring_up_command, load_sdk, motor_features
from .config_bi_yam_follower import BiYamFollowerConfig, YamArmConfig

logger = logging.getLogger(__name__)

SIDES = ("left", "right")


class BiYamFollower(Robot):
    """Two YAM arms driven through the I2RT SDK.

    Observation and action keys follow LeRobot's convention: `left_joint_1.pos` ... `left_joint_6.pos`,
    `left_gripper.pos`, then the same for `right_`. Joints are absolute radians; grippers run from
    0 (closed) to 1 (open). That is 14 values in the order left joints, left gripper, right joints,
    right gripper, the action space most bimanual YAM policies are trained on.
    """

    config_class = BiYamFollowerConfig
    name = "bi_yam_follower"

    def __init__(self, config: BiYamFollowerConfig):
        super().__init__(config)
        self.config = config
        self.cameras = make_cameras_from_configs(config.cameras)
        self.arms: dict[str, object] = {}
        self._start_pose: dict[str, np.ndarray] = {}

    @property
    def _motors_ft(self) -> dict[str, type]:
        return {**motor_features("left"), **motor_features("right")}

    @property
    def _cameras_ft(self) -> dict[str, tuple]:
        return {cam: (self.config.cameras[cam].height, self.config.cameras[cam].width, 3) for cam in self.cameras}

    @cached_property
    def observation_features(self) -> dict[str, type | tuple]:
        return {**self._motors_ft, **self._cameras_ft}

    @cached_property
    def action_features(self) -> dict[str, type]:
        return self._motors_ft

    @property
    def is_connected(self) -> bool:
        return len(self.arms) == 2 and all(cam.is_connected for cam in self.cameras.values())

    def _arm_config(self, side: str) -> YamArmConfig:
        return self.config.left_arm if side == "left" else self.config.right_arm

    def _open_arm(self, side: str):
        get_yam_robot, ArmType, GripperType = load_sdk()
        cfg = self._arm_config(side)
        if not self.config.sim:
            state = can_interface_state(cfg.channel)
            if state in ("missing", "down"):
                raise ConnectionError(
                    f"{side} YAM arm: CAN interface '{cfg.channel}' is {state}. Bring it up with:\n"
                    f"    {bring_up_command(cfg.channel)}"
                )
        return get_yam_robot(
            channel=cfg.channel,
            arm_type=ArmType.from_string_name(cfg.arm_type),
            gripper_type=GripperType(cfg.gripper_type),
            zero_gravity_mode=False,  # hold position until the first action arrives
            sim=self.config.sim,
        )

    @check_if_already_connected
    def connect(self, calibrate: bool = True) -> None:
        try:
            for side in SIDES:
                self.arms[side] = self._open_arm(side)
                self._start_pose[side] = np.array(self.arms[side].get_joint_pos(), dtype=float)
                n = len(self._start_pose[side])
                if n != NUM_JOINTS + 1:
                    raise ConnectionError(
                        f"{side} YAM arm reports {n} joints; this driver expects 6 joints plus a gripper"
                    )
        except Exception:
            self._close_arms(return_to_start=False)
            raise
        for cam in self.cameras.values():
            cam.connect()
        self.configure()
        logger.info(f"{self} connected.")

    @property
    def is_calibrated(self) -> bool:
        # YAM motors have absolute encoders and the SDK calibrates the grippers: nothing to store.
        return True

    def calibrate(self) -> None:
        logger.info("YAM arms use absolute encoders; no LeRobot calibration is needed.")

    def configure(self) -> None:
        pass

    def setup_motors(self) -> None:
        raise NotImplementedError("YAM motor IDs are set at the factory; use I2RT's tools to change them.")

    def _read(self, side: str) -> np.ndarray:
        return np.asarray(self.arms[side].get_joint_pos(), dtype=float)

    @check_if_not_connected
    def get_observation(self) -> dict:
        obs: dict = {}
        for side in SIDES:
            q = self._read(side)
            for i, name in enumerate(JOINT_NAMES):
                obs[f"{side}_{name}.pos"] = float(q[i])
            obs[f"{side}_{GRIPPER}.pos"] = float(q[NUM_JOINTS])
        for key, cam in self.cameras.items():
            obs[key] = cam.read_latest()
        return obs

    @check_if_not_connected
    def send_action(self, action: dict) -> dict:
        sent: dict = {}
        for side in SIDES:
            current = self._read(side)
            target = current.copy()
            for i, name in enumerate([*JOINT_NAMES, GRIPPER]):
                key = f"{side}_{name}.pos"
                if key in action:
                    target[i] = float(action[key])
            target[NUM_JOINTS] = float(np.clip(target[NUM_JOINTS], 0.0, 1.0))
            limit = self.config.max_relative_target
            if limit is not None:
                step = np.clip(target[:NUM_JOINTS] - current[:NUM_JOINTS], -limit, limit)
                target[:NUM_JOINTS] = current[:NUM_JOINTS] + step
            self.arms[side].command_joint_pos(target)
            for i, name in enumerate([*JOINT_NAMES, GRIPPER]):
                sent[f"{side}_{name}.pos"] = float(target[i])
        return sent

    def _return_to_start(self) -> None:
        """Glide both arms back to where they were at connect, so releasing torque is safe."""
        duration = max(self.config.return_duration_s, 0.5)
        steps = int(duration * 50)
        starts = {side: self._read(side) for side in self.arms}
        for k in range(1, steps + 1):
            s = k / steps
            s = s * s * (3 - 2 * s)  # smoothstep
            for side, arm in self.arms.items():
                goal = self._start_pose.get(side, starts[side])
                arm.command_joint_pos(starts[side] + (goal - starts[side]) * s)
            time.sleep(duration / steps)

    def _close_arms(self, return_to_start: bool) -> None:
        if return_to_start and self.arms:
            try:
                self._return_to_start()
            except Exception as exc:  # keep going: the motors must still be released
                logger.warning(f"Could not return YAM arms to their start pose: {exc}")
        if self.arms and not self.config.sim:
            logger.warning("Releasing YAM motors: support both arms, they will no longer hold position.")
        for side in list(self.arms):
            try:
                self.arms[side].close()
            finally:
                del self.arms[side]

    @check_if_not_connected
    def disconnect(self) -> None:
        self._close_arms(return_to_start=self.config.return_to_start)
        for cam in self.cameras.values():
            cam.disconnect()
        logger.info(f"{self} disconnected.")

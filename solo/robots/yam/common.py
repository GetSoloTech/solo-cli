"""Shared helpers for the YAM driver: joint naming, SDK loading and CAN checks."""

from __future__ import annotations

import logging
from pathlib import Path

logger = logging.getLogger(__name__)

NUM_JOINTS = 6
JOINT_NAMES = [f"joint_{i}" for i in range(1, NUM_JOINTS + 1)]
GRIPPER = "gripper"
ARM_TYPES = ("yam", "yam_pro", "yam_ultra", "yam_ultra_2", "big_yam")
FOLLOWER_GRIPPERS = ("linear_4310", "linear_3507", "crank_4310", "flexible_4310")
LEADER_GRIPPERS = ("yam_teaching_handle_v1", "yam_teaching_handle_v2")

INSTALL_HINT = (
    "The I2RT SDK is not installed. Install it with:\n"
    '    pip install "solo-cli[yam]"\n'
    "or: pip install git+https://github.com/i2rt-robotics/i2rt"
)


def motor_features(side: str) -> dict[str, type]:
    """`left_joint_1.pos` ... `left_joint_6.pos`, `left_gripper.pos` (radians; gripper 0 closed to 1 open)."""
    return {f"{side}_{name}.pos": float for name in [*JOINT_NAMES, GRIPPER]}


def load_sdk():
    """Import the I2RT SDK lazily, with an install hint instead of a bare ImportError."""
    try:
        from i2rt.robots.get_robot import get_yam_robot
        from i2rt.robots.utils import ArmType, GripperType
    except ImportError as exc:  # pragma: no cover - depends on the optional extra
        raise ImportError(INSTALL_HINT) from exc
    return get_yam_robot, ArmType, GripperType


def can_interface_state(channel: str) -> str:
    """Return the Linux link state of a CAN interface ('up', 'down', 'missing' or 'unknown')."""
    if channel.startswith("ecat:"):
        return "unknown"
    net = Path("/sys/class/net") / channel
    if not net.exists():
        return "missing"
    try:
        state = (net / "operstate").read_text().strip().lower()
    except OSError:
        return "unknown"
    # CAN links often report 'unknown' while up; the IFF_UP flag is the reliable signal.
    try:
        flags = int((net / "flags").read_text().strip(), 16)
        if flags & 0x1:
            return "up"
    except (OSError, ValueError):
        pass
    return state or "unknown"


def bring_up_command(channel: str) -> str:
    return f"sudo ip link set {channel} up type can bitrate 1000000"

"""I2RT YAM arms: a bimanual follower and its teaching-handle leaders, over CAN.

Needs the I2RT SDK: `pip install "solo-cli[yam]"` (or `pip install git+https://github.com/i2rt-robotics/i2rt`).
Importing this package only registers the configs; the SDK loads when you connect.
"""

from .config_bi_yam_follower import BiYamFollowerConfig, YamArmConfig
from .config_bi_yam_leader import BiYamLeaderConfig, YamLeaderArmConfig

__all__ = ["BiYamFollowerConfig", "BiYamLeaderConfig", "YamArmConfig", "YamLeaderArmConfig"]

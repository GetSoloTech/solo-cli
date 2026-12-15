"""Robot drivers that solo-cli ships itself, on top of the LeRobot robots in solo-bot.

Each driver follows LeRobot's Robot / Teleoperator interface and registers its config with
LeRobot's choice registry, so `lerobot` record, teleoperate and inference load it like a
built-in robot. Import a driver's config module before building its config.
"""

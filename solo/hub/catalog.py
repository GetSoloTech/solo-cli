"""Solo Hub catalog: robots, skills and workshops.

hub.getsolo.tech is the source of truth (`GET /api/v1/{robots,skills,workshops}`, public).
Each list also ships with the CLI, so `solo robots`, `solo skills` and `solo workshops`
work offline and on a Hub that predates these endpoints. Only stdlib + requests.
"""

from __future__ import annotations

import json
from importlib import resources
from typing import Any

from solo.hub.constants import SOLO_HUB_API_BASE

HUB_TIMEOUT_S = 4
KINDS = ("robots", "skills", "workshops")

# Robots solo-cli drives. `cli_types` are the values `solo robo` stores as lerobot.robot_type;
# `policies` are the ones `solo robo --train` offers for it. Keep in sync with the Hub's robots page.
ROBOTS: list[dict[str, Any]] = [
    {
        "slug": "so101",
        "name": "SO-101 (SO-ARM101)",
        "kind": "arm",
        "cli_types": ["so101", "so100", "bi_so101", "bi_so100"],
        "policies": ["smolvla", "act", "pi0", "pi05", "diffusion", "tdmpc"],
        "summary": "Open-source 6-DOF leader/follower arm (Feetech STS3215). The default Solo robot.",
    },
    {
        "slug": "koch",
        "name": "Koch v1.1",
        "kind": "arm",
        "cli_types": ["koch"],
        "policies": ["act", "smolvla", "diffusion"],
        "summary": "Dynamixel leader/follower arm, the original LeRobot teleop kit.",
    },
    {
        "slug": "lekiwi",
        "name": "LeKiwi",
        "kind": "mobile manipulator",
        "cli_types": [],
        "policies": ["act", "smolvla"],
        "summary": "Three-omniwheel base with an SO-101 arm; navigation skills now, `solo robo` support next.",
    },
    {
        "slug": "realman-r1d2",
        "name": "OpenDroid / Realman R1D2",
        "kind": "dual-arm",
        "cli_types": ["realman_r1d2"],
        "policies": ["act", "smolvla", "pi05"],
        "summary": "Dual 7-DOF Realman arms, teleoperated with an SO-101 leader.",
    },
    {
        "slug": "yam",
        "name": "I2RT YAM (bimanual)",
        "kind": "dual-arm",
        "cli_types": ["bi_yam"],
        "policies": ["pi05", "groot", "act"],
        "summary": "Bimanual 6-DOF arms on CAN bus with leader arms; `pip install \"solo-cli[yam]\"`.",
    },
    {
        "slug": "unitree-g1",
        "name": "Unitree G1",
        "kind": "humanoid",
        "cli_types": [],
        "policies": ["groot"],
        "summary": "Humanoid; skills and policies on the Hub, not yet driven by `solo robo`.",
    },
]


def _bundled(kind: str) -> list[dict]:
    if kind == "robots":
        return [dict(r) for r in ROBOTS]
    if kind == "skills":
        from solo.skills import REGISTRY

        packs: dict[str, dict] = {}
        for name, skill in sorted(REGISTRY.items()):
            pack = packs.setdefault(skill.category, {"slug": skill.category, "functions": []})
            pack["functions"].append(name)
        return list(packs.values())
    if kind == "workshops":
        return load_workshop_index()
    raise ValueError(f"unknown catalog: {kind}")


def fetch(kind: str, offline: bool = False) -> tuple[list[dict], str]:
    """Return (items, source) where source is 'hub' or 'bundled'."""
    if kind not in KINDS:
        raise ValueError(f"unknown catalog: {kind}")
    if not offline:
        try:
            import requests

            resp = requests.get(f"{SOLO_HUB_API_BASE}/api/v1/{kind}", timeout=HUB_TIMEOUT_S)
            if resp.status_code == 200 and "json" in resp.headers.get("content-type", ""):
                items = resp.json().get("data")
                if isinstance(items, list) and items:
                    return items, "hub"
        except Exception:
            pass  # offline, or a Hub without this endpoint
    return _bundled(kind), "bundled"


def find_robot(name: str, robots: list[dict] | None = None) -> dict | None:
    """Match a Hub slug, a `solo robo` type (so101, bi_yam) or a display name, case-insensitively."""
    key = name.strip().lower().replace(" ", "-")
    for robot in robots or ROBOTS:
        names = {robot["slug"], robot["name"].lower().replace(" ", "-"), *robot.get("cli_types", [])}
        if key in {n.lower() for n in names}:
            return robot
    return None


# ---------------------------------------------------------------- workshops (bundled)


def workshops_root():
    return resources.files("solo") / "workshops"


def load_workshop_index() -> list[dict]:
    """The generated index of every bundled workshop manifest (solo/workshops/index.json)."""
    return json.loads((workshops_root() / "index.json").read_text(encoding="utf-8"))["workshops"]

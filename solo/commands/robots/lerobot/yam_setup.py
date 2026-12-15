"""
I2RT YAM setup: CAN interfaces and hardware variants for the bimanual YAM robot.

YAM arms talk over CAN (one adapter per arm, 1 Mbit/s) instead of USB serial, so there is
no port scan or motor ID step. Setup records which interface each arm is on and checks that
the interfaces are up.
"""

from typing import Dict, Optional

import typer
from rich.prompt import Confirm, Prompt

from solo.robots.yam.common import (
    ARM_TYPES,
    FOLLOWER_GRIPPERS,
    LEADER_GRIPPERS,
    bring_up_command,
    can_interface_state,
)

DEFAULT_YAM_CONFIG = {
    'left_channel': 'can0',
    'right_channel': 'can1',
    'left_leader_channel': 'can2',
    'right_leader_channel': 'can3',
    'arm_type': 'yam',
    'gripper_type': 'linear_4310',
    'leader_gripper_type': 'yam_teaching_handle_v1',
    'max_relative_target': 0.2,
}

CHANNEL_KEYS = [
    ('left_channel', 'Left follower arm'),
    ('right_channel', 'Right follower arm'),
    ('left_leader_channel', 'Left leader arm'),
    ('right_leader_channel', 'Right leader arm'),
]


def load_yam_config(config: dict) -> Dict:
    """Saved YAM settings merged over the defaults."""
    saved = (config or {}).get('lerobot', {}).get('yam_config') or (config or {}).get('yam_config') or {}
    return {**DEFAULT_YAM_CONFIG, **saved}


def prompt_yam_config(existing: Optional[Dict] = None, leaders: bool = True) -> Dict:
    """Ask for each arm's CAN interface and the hardware variants."""
    cfg = {**DEFAULT_YAM_CONFIG, **(existing or {})}
    typer.echo("\n🔌 CAN interfaces (one CAN adapter per arm). List them with: ls /sys/class/net | grep can")
    for key, label in CHANNEL_KEYS:
        if not leaders and 'leader' in key:
            continue
        cfg[key] = Prompt.ask(f"   {label}", default=cfg[key]).strip()
    cfg['arm_type'] = Prompt.ask("YAM arm variant", choices=list(ARM_TYPES), default=cfg['arm_type'])
    cfg['gripper_type'] = Prompt.ask("Follower gripper", choices=list(FOLLOWER_GRIPPERS), default=cfg['gripper_type'])
    if leaders:
        cfg['leader_gripper_type'] = Prompt.ask(
            "Leader teaching handle", choices=list(LEADER_GRIPPERS), default=cfg['leader_gripper_type']
        )
    return cfg


def check_yam_interfaces(cfg: Dict, leaders: bool = True) -> bool:
    """Report each CAN interface's state; print the bring-up command for any that are down."""
    ok = True
    typer.echo("\n🩺 Checking CAN interfaces:")
    for key, label in CHANNEL_KEYS:
        if not leaders and 'leader' in key:
            continue
        channel = cfg.get(key)
        state = can_interface_state(channel)
        icon = "✅" if state in ("up", "unknown") else "❌"
        typer.echo(f"   {icon} {label}: {channel} ({state})")
        if state in ("missing", "down"):
            ok = False
            if state == "down":
                typer.echo(f"      Bring it up: {bring_up_command(channel)}")
            else:
                typer.echo("      Not found: check the USB-CAN adapter, then `ls /sys/class/net`.")
    if not ok:
        typer.echo("   Tip: I2RT's devices/install_devices.sh brings CAN up on every boot with stable names.")
    return ok


def get_yam_configs(config: dict, leaders: bool = True, ask: bool = False) -> Dict:
    """Load the saved YAM settings (prompting if asked or never set) and check the CAN links."""
    cfg = load_yam_config(config)
    saved = (config or {}).get('lerobot', {}).get('yam_config')
    if ask or not saved:
        cfg = prompt_yam_config(cfg, leaders=leaders)
    else:
        typer.echo(
            f"🔌 YAM on CAN: followers {cfg['left_channel']}/{cfg['right_channel']}"
            + (f", leaders {cfg['left_leader_channel']}/{cfg['right_leader_channel']}" if leaders else "")
        )
    check_yam_interfaces(cfg, leaders=leaders)
    return cfg


def setup_yam(config: dict, reuse: bool = False) -> Optional[Dict]:
    """`solo robo --motors` for YAM: record CAN interfaces and variants, then verify the links."""
    from solo.commands.robots.lerobot.config import save_lerobot_config

    typer.echo("\n🤖 I2RT YAM setup (CAN bus)")
    typer.echo("   YAM motors have factory IDs and absolute encoders: no motor ID or calibration step.")
    try:
        import i2rt  # noqa: F401
    except ImportError:
        typer.echo('⚠️  The I2RT SDK is not installed. Install it with: pip install "solo-cli[yam]"')
    cfg = load_yam_config(config)
    if not (reuse and (config or {}).get('lerobot', {}).get('yam_config')):
        cfg = prompt_yam_config(cfg)
    links_ok = check_yam_interfaces(cfg)
    save_lerobot_config(config, {'yam_config': cfg})
    if links_ok:
        typer.echo("✅ YAM setup saved. Next: solo robo --teleop")
    else:
        typer.echo("⚠️  YAM setup saved, but some CAN interfaces are not up yet.")
    return cfg

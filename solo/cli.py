import typer
from typing import Optional

app = typer.Typer(
    help=(
        "Solo CLI: run robots (setup, calibrate, teleop, record, train, deploy) and manage their "
        "assets on Solo Hub: robots, models, skills and workshops. LLM/VLM serving and routing "
        "live in solo-router."
    ),
    no_args_is_help=True,
)

# Commands import their implementation inside the function body, so `solo --help` stays fast.


@app.command()
def robo(
    motors: Optional[str] = typer.Option(
        None,
        "--motors",
        help="Setup motor IDs: 'leader', 'follower', or 'all'",
    ),
    calibrate: Optional[str] = typer.Option(
        None,
        "--calibrate",
        help="Calibrate robot arms: 'leader', 'follower', or 'all' (requires motor setup)",
    ),
    teleop: bool = typer.Option(False, "--teleop", help="Start teleoperation (requires calibrated arms)"),
    record: bool = typer.Option(False, "--record", help="Record data for training (requires calibrated arms)"),
    train: bool = typer.Option(False, "--train", help="Train a model (requires recorded data)"),
    inference: bool = typer.Option(False, "--inference", help="Run a trained policy on the robot"),
    replay: bool = typer.Option(False, "--replay", help="Replay actions from a recorded dataset episode"),
    scan: bool = typer.Option(False, "--scan", help="Scan for connected motors on all serial ports"),
    diagnose: bool = typer.Option(False, "--diagnose", help="Run detailed connection diagnostics on all ports"),
    setup_usb: bool = typer.Option(False, "--setup-usb", help="Set up USB serial permissions for the arms (once per machine)"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Automatically use saved settings if available"),
    # Replay-specific options (non-interactive)
    dataset: Optional[str] = typer.Option(None, "--dataset", help="Dataset repository ID for replay (e.g., 'organize_fennel_seed')"),
    episode: Optional[int] = typer.Option(None, "--episode", help="Episode number to replay (default: 0)"),
    follower_id: Optional[str] = typer.Option(None, "--follower-id", help="Follower arm ID for replay (e.g., 'follower_right')"),
    fps: Optional[int] = typer.Option(None, "--fps", help="Frames per second for replay (default: 30)"),
):
    """
    Robotics operations: USB setup, motor setup, calibration, teleoperation, recording, training, replay and inference
    """
    if setup_usb:
        from solo.commands.setup_usb import setup_usb as _setup_usb
        _setup_usb(auto_confirm=yes)
        return
    if scan:
        from solo.commands.robots.lerobot.scan import scan_motors
        scan_motors()
        return
    if diagnose:
        from solo.commands.robots.lerobot.scan import diagnose_all_ports
        diagnose_all_ports()
        return
    from solo.commands.robo import robo as _robo
    _robo(motors, calibrate, teleop, record, train, inference, replay, yes, dataset, episode, follower_id, fps)


@app.command()
def setup():
    """
    Get this machine ready: HuggingFace login, hardware check, your robot, and Solo Hub login.
    """
    from solo.main import setup as _setup
    _setup()


@app.command()
def login(
    force: bool = typer.Option(False, "--force", "-f", help="Force re-authentication even if already logged in"),
):
    """
    Log in to Solo Hub using device-code authentication.
    """
    from solo.commands.login import login as _login
    _login(force=force)


@app.command()
def logout():
    """
    Log out of Solo Hub by removing stored credentials.
    """
    from solo.commands.logout import logout as _logout
    _logout()


@app.command()
def whoami():
    """
    Display your Solo Hub profile, organization, and subscription info.
    """
    from solo.commands.whoami import whoami as _whoami
    _whoami()



@app.command()
def ui(
    port: int = typer.Option(41414, "--port", "-p", help="Local port for the bridge (a free one is used if taken)"),
    no_browser: bool = typer.Option(False, "--no-browser", help="Print the link instead of opening the browser"),
    engine: Optional[str] = typer.Option(None, "--engine", help="Engine Solo App chats with (vllm, ollama, llamacpp, sglang); default: the local swarm node"),
    url: Optional[str] = typer.Option(None, "--url", help="OpenAI-compatible base URL of that engine, e.g. http://127.0.0.1:8000/v1"),
):
    """Open Solo App (app.getsolo.tech) in your browser, connected to this machine."""
    from solo.commands.ui import ui as _ui

    _ui(port=port, open_browser=not no_browser, engine=engine, url=url)

# Solo Hub asset groups. Each sub-app imports only typer and rich at load time.
from solo.commands.robots_cmd import app as _robots_app  # noqa: E402
from solo.commands.models import app as _models_app  # noqa: E402
from solo.commands.skills import app as _skills_app  # noqa: E402
from solo.commands.workshops import app as _workshops_app  # noqa: E402

app.add_typer(_robots_app, name="robots")
app.add_typer(_models_app, name="models")
app.add_typer(_skills_app, name="skills")
app.add_typer(_workshops_app, name="workshops")


# ------------------------------------------------------------------ aliases kept for old scripts


@app.command(hidden=True)
def download(
    model: str = typer.Argument(..., help="Model identifier: 'org/model_name' or 'solo:org/model_name'"),
    local_dir: str = typer.Option(None, "--local-dir", "-d", help="Download into a local directory instead of the cache"),
):
    """Alias of `solo models download`."""
    from solo.commands.download import download as _download
    _download(model, local_dir=local_dir)


@app.command(name="setup-usb", hidden=True)
def setup_usb_cmd(yes: bool = typer.Option(False, "--yes", "-y", help="Skip confirmation prompt (Linux only)")):
    """Alias of `solo robo --setup-usb`."""
    from solo.commands.setup_usb import setup_usb
    setup_usb(auto_confirm=yes)


# ------------------------------------------------------------------ moved to solo-router / solo-swarm

_PASS = {"allow_extra_args": True, "ignore_unknown_options": True}


@app.command(hidden=True, context_settings=_PASS)
def serve(
    model: Optional[str] = typer.Option(None, "--model", "-m"),
    server: Optional[str] = typer.Option(None, "--server", "-s"),
):
    """Moved: serve models with solo-swarm."""
    from solo.commands.moved import moved
    moved("serve", engine=server, model=model)


@app.command(hidden=True, context_settings=_PASS)
def status(model: Optional[str] = typer.Argument(None)):
    """Moved: `solo models status <org/model>`, or solo-swarm for servers."""
    if model:
        from solo.commands.model_status import model_status
        model_status(model)
        return
    from solo.commands.moved import moved
    moved("status")


@app.command(hidden=True, context_settings=_PASS)
def stop():
    """Moved to solo-swarm."""
    from solo.commands.moved import moved
    moved("stop")


@app.command(hidden=True, context_settings=_PASS)
def test():
    """Moved to solo-router."""
    from solo.commands.moved import moved
    moved("test")


@app.command(name="list", hidden=True, context_settings=_PASS)
def list_models():
    """Moved: `solo models list`, or solo-swarm for local engines."""
    from solo.commands.moved import moved
    moved("list")


@app.command(hidden=True, context_settings=_PASS)
def benchmark():
    """Moved to solo-swarm."""
    from solo.commands.moved import moved
    moved("benchmark")

# `solo swarm ...`: share the served model with the solo-swarm network. Imports typer and rich only.
from solo.commands.swarm import app as _swarm_app  # noqa: E402

app.add_typer(_swarm_app, name="swarm")


if __name__ == "__main__":
    app()

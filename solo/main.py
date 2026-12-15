"""`solo setup`: get a machine ready to run robots and pull assets from Solo Hub.

Model serving moved to solo-router / solo-swarm, so setup no longer configures an
inference server. It saves HuggingFace credentials (datasets and policies), the
machine's hardware (training needs a GPU), the robot you use, and offers a Solo Hub login.
"""

import json
import os
from pathlib import Path

import typer
from rich.console import Console
from rich.prompt import Confirm, Prompt

from solo.config import CONFIG_PATH
from solo.utils.hardware import hardware_info

console = Console()


def _load_config() -> dict:
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            pass
    return {}


def setup():
    """Interactive setup; saves ~/.solo/config.json."""
    config = _load_config()
    typer.echo("💾 Setting up Solo CLI for your robot...")

    # Step 1: HuggingFace, for LeRobot datasets and pretrained policies.
    typer.echo("\n🔐 Step 1: HuggingFace (datasets and pretrained policies)")
    hf = config.get("hugging_face", {})
    if hf.get("token") and Confirm.ask(f"Keep the saved HuggingFace login ({hf.get('username', '?')})?", default=True):
        hf_username, hf_token = hf.get("username", ""), hf["token"]
    else:
        hf_username = Prompt.ask("Enter your HuggingFace username")
        typer.echo("You can get a token from: https://huggingface.co/settings/tokens")
        hf_token = typer.prompt("Enter your HuggingFace token", hide_input=True, show_default=False)
    Path(".env").write_text(f"# HuggingFace Configuration\nHUGGINGFACE_USERNAME={hf_username}\nHUGGINGFACE_TOKEN={hf_token}\n")
    config["hugging_face"] = {"username": hf_username, "token": hf_token}

    # Step 2: hardware. Teleop and recording run anywhere; training wants a GPU.
    typer.echo("\n🔍 Step 2: Checking this machine...\n")
    cpu_model, cpu_cores, memory_gb, gpu_vendor, gpu_model, gpu_memory, backend, os_name = hardware_info(typer)
    use_gpu = gpu_vendor != "None" and Confirm.ask(f"Use the {gpu_model} GPU for training and policies?", default=True)
    if gpu_vendor == "None":
        typer.echo("No GPU found: teleop, recording and skills work; train on a GPU machine or with Solo Hub.")
    config["hardware"] = {
        "use_gpu": use_gpu,
        "cpu_model": cpu_model,
        "cpu_cores": cpu_cores,
        "memory_gb": memory_gb,
        "gpu_vendor": gpu_vendor,
        "gpu_model": gpu_model,
        "gpu_memory": gpu_memory,
        "compute_backend": backend,
        "os": os_name,
    }

    # Step 3: the robot. `solo robo` reads lerobot.robot_type and skips its own prompt.
    typer.echo("\n🤖 Step 3: Your robot")
    from solo.commands.robots.lerobot.utils.helper import prompt_robot_type_selection

    current = config.get("lerobot", {}).get("robot_type", "so101")
    robot_type = prompt_robot_type_selection(default=current)
    config.setdefault("lerobot", {})["robot_type"] = robot_type
    config.pop("server", None)  # the old inference-server choice; solo-router owns that now

    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w") as f:
        json.dump(config, f, indent=4)
    typer.echo(f"✅ Saved {CONFIG_PATH}")

    # Step 4: Solo Hub, for models, robots, skills and workshops.
    from solo.hub.auth import get_stored_token

    if not get_stored_token() and Confirm.ask("\n🌐 Log in to Solo Hub now (models, skills, workshops)?", default=True):
        from solo.commands.login import login

        login(force=False)

    console.print(
        "\n[bold green]Ready.[/] Next:\n"
        "  solo robo --setup-usb          # serial-port permissions for the arms\n"
        f"  solo robots show {robot_type:<13} # models, skills and workshops for your robot\n"
        f"  solo workshops list --robot {robot_type}\n"
        "  [dim]Share a local LLM/VLM and use the swarm: solo swarm join (serving lives in solo-router)[/]"
    )

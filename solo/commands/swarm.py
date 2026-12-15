"""`solo swarm`: share the model `solo serve` runs with the solo-swarm network, and use the network.

solo-swarm (https://github.com/ddiddi/solo-router/tree/main/swarm) is a separate Rust binary. This
module finds or installs it, registers the server `solo serve` started as a local engine, and runs
the node. Everything else is passed through to the binary.

Only typer and rich are imported at module level; the rest is standard library.
"""

from __future__ import annotations

import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import List, Optional

import typer
from rich.console import Console

app = typer.Typer(help="Share your local model with the solo-swarm network and use everyone else's.",
                  no_args_is_help=True)
console = Console()

INSTALL_URL = "https://raw.githubusercontent.com/ddiddi/solo-router/main/swarm/install.sh"
# solo serve's server types -> solo-swarm engine names
ENGINES = {"vllm": "vllm", "ollama": "ollama", "llama.cpp": "llamacpp"}
PASSTHROUGH = {"allow_extra_args": True, "ignore_unknown_options": True}


# ---------------------------------------------------------------- pure helpers (tested)

def solo_dir() -> Path:
    return Path(os.environ.get("SOLO_HOME") or Path.home() / ".solo")


def config_path() -> Path:
    return solo_dir() / "config.json"


def pid_path() -> Path:
    return solo_dir() / "swarm.pid"


def log_path() -> Path:
    return solo_dir() / "logs" / "swarm.log"


def find_binary() -> Optional[str]:
    """solo-swarm from $SOLO_SWARM_BIN, PATH, or the installer's default location."""
    explicit = os.environ.get("SOLO_SWARM_BIN")
    if explicit:
        return explicit if os.path.exists(explicit) else None
    found = shutil.which("solo-swarm")
    if found:
        return found
    for candidate in (Path.home() / ".local" / "bin" / "solo-swarm", Path.home() / ".cargo" / "bin" / "solo-swarm"):
        if candidate.exists():
            return str(candidate)
    return None


def active_engine(config: dict) -> Optional[dict]:
    """The server `solo serve` last started, as a solo-swarm engine: {engine, url, model}.

    Ollama behind `solo serve` and vLLM / llama.cpp all expose the OpenAI API under /v1.
    """
    active = config.get("active_model") or {}
    server = active.get("server")
    engine = ENGINES.get(server or "")
    if not engine:
        return None
    port = active.get("port") or (config.get("server", {}).get(server, {}) or {}).get("default_port") or 5070
    return {"engine": engine, "url": f"http://127.0.0.1:{port}/v1", "model": active.get("name") or ""}


def join_commands(binary: str, engine: Optional[dict], share: bool = True, slots: int = 4,
                  bootstrap: Optional[List[str]] = None, http: Optional[str] = None) -> List[List[str]]:
    """The solo-swarm invocations `solo swarm join` runs, in order. The last one is the node."""
    cmds = [[binary, "init"]]
    if engine:
        add = [binary, "local", "add", engine["engine"], "--url", engine["url"], "--slots", str(slots)]
        if not share:
            add.append("--no-share")
        cmds.append(add)
    node = [binary, "node"]
    if bootstrap:
        node += ["--bootstrap", ",".join(bootstrap)]
    if http:
        node += ["--http", http]
    cmds.append(node)
    return cmds


def running_pid() -> Optional[int]:
    try:
        pid = int(pid_path().read_text().strip())
    except (OSError, ValueError):
        return None
    try:
        os.kill(pid, 0)
    except OSError:
        return None
    return pid


# ---------------------------------------------------------------- commands

def _binary() -> str:
    binary = find_binary()
    if not binary:
        console.print("[red]solo-swarm is not installed.[/red] Run [bold]solo swarm install[/bold].")
        raise typer.Exit(1)
    return binary


def _load_config() -> dict:
    try:
        return json.loads(config_path().read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def _pass(args: List[str]) -> None:
    raise typer.Exit(subprocess.call([_binary(), *args]))


@app.command()
def install(force: bool = typer.Option(False, "--force", help="Reinstall even if solo-swarm is found")):
    """Install the solo-swarm binary (prebuilt and checksum-verified, or built from source)."""
    found = find_binary()
    if found and not force:
        console.print(f"solo-swarm is already installed: [bold]{found}[/bold]")
        return
    if sys.platform == "win32":
        console.print("No Windows installer yet. Use WSL, or build it: "
                      "[bold]cargo install --git https://github.com/ddiddi/solo-router solo-swarm[/bold]")
        raise typer.Exit(1)
    console.print(f"Running the installer from {INSTALL_URL}")
    script = subprocess.run(["curl", "-fsSL", INSTALL_URL], capture_output=True)
    if script.returncode != 0:
        console.print("[red]Could not download the installer.[/red] Build from source instead: "
                      "[bold]cargo install --git https://github.com/ddiddi/solo-router solo-swarm[/bold]")
        raise typer.Exit(1)
    raise typer.Exit(subprocess.run(["sh"], input=script.stdout).returncode)


@app.command()
def join(
    bootstrap: Optional[List[str]] = typer.Option(None, "--bootstrap", "-b", help="A peer to join through (host:port). Repeatable."),
    no_share: bool = typer.Option(False, "--no-share", help="Use the swarm without serving your model (grace credit only)."),
    slots: int = typer.Option(4, "--slots", help="Concurrent requests your model serves for the swarm."),
    http: Optional[str] = typer.Option(None, "--http", help="Address of the node's API (default 127.0.0.1:8899)."),
    foreground: bool = typer.Option(False, "--foreground", "-f", help="Run the node in this terminal."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print the commands without running them."),
):
    """Share the model `solo serve` is running and join the swarm.

    Serving earns credit; credit pays for the inference you use from other members.
    """
    binary = "solo-swarm" if dry_run and not find_binary() else _binary()
    engine = active_engine(_load_config())
    cmds = join_commands(binary, engine, share=not no_share, slots=slots, bootstrap=bootstrap, http=http)
    if dry_run:
        for cmd in cmds:
            print(" ".join(cmd))
        return
    if engine is None:
        console.print("[yellow]No running model found.[/yellow] Start one with [bold]solo serve[/bold] to earn "
                      "credit; joining without one gives you grace credit only.")
    else:
        console.print(f"Sharing [bold]{engine['model'] or engine['engine']}[/bold] from {engine['url']}"
                      + (" (local use only)" if no_share else ""))
    if running_pid():
        console.print(f"A swarm node is already running (pid {running_pid()}). Stop it with [bold]solo swarm leave[/bold].")
        raise typer.Exit(1)
    for cmd in cmds[:-1]:
        done = subprocess.run(cmd, capture_output=True, text=True)
        if done.returncode != 0:
            console.print(f"[red]{' '.join(cmd[1:])} failed:[/red] {(done.stderr or done.stdout).strip()}")
            if cmd[1] == "local":
                console.print("Is the server from [bold]solo serve[/bold] still running? Check with [bold]solo status[/bold].")
            raise typer.Exit(1)
    node = cmds[-1]
    if foreground:
        raise typer.Exit(subprocess.call(node))
    log_path().parent.mkdir(parents=True, exist_ok=True)
    with open(log_path(), "ab") as log:
        proc = subprocess.Popen(node, stdout=log, stderr=log, start_new_session=True)
    time.sleep(1.0)
    if proc.poll() is not None:
        console.print(f"[red]The node stopped right away.[/red] See {log_path()}")
        raise typer.Exit(1)
    pid_path().write_text(str(proc.pid))
    api = http or "127.0.0.1:8899"
    console.print(f"[green]Joined.[/green] Node pid {proc.pid}, log {log_path()}")
    console.print(f"OpenAI-compatible API: [bold]http://{api}/api/v1[/bold]  ·  connect an agent: "
                  "[bold]solo swarm connect claude-code[/bold]  ·  credit: [bold]solo swarm wallet[/bold]")


@app.command()
def leave():
    """Stop the swarm node started by `solo swarm join`."""
    pid = running_pid()
    if not pid:
        console.print("No swarm node is running.")
        return
    os.kill(pid, signal.SIGTERM)
    pid_path().unlink(missing_ok=True)
    console.print(f"Stopped the swarm node (pid {pid}).")


@app.command()
def status():
    """Is the node running, and what does it see?"""
    pid = running_pid()
    console.print(f"node: {'running, pid ' + str(pid) if pid else 'not running (solo swarm join)'}")
    if pid:
        _pass(["network"])


@app.command(context_settings=PASSTHROUGH)
def wallet(ctx: typer.Context):
    """Your credit: earned, spent, level, and what each model pays."""
    _pass(["wallet", *ctx.args])


@app.command(context_settings=PASSTHROUGH)
def leaderboard(ctx: typer.Context):
    """Top contributors your node knows of."""
    _pass(["leaderboard", *ctx.args])


@app.command(context_settings=PASSTHROUGH)
def network(ctx: typer.Context):
    """The network scoreboard: tokens served, members, devices."""
    _pass(["network", *ctx.args])


@app.command(context_settings=PASSTHROUGH)
def privacy(ctx: typer.Context):
    """What peers can see: `status`, `set <mode>`, `add-term`, `test "<text>"`, `network-key`."""
    _pass(["privacy", *(ctx.args or ["status"])])


@app.command(context_settings=PASSTHROUGH)
def connect(ctx: typer.Context, app_name: str = typer.Argument(..., metavar="APP", help="claude-code, codex, opencode, kilo, hermes, goose, ...")):
    """Point a coding agent at your node."""
    _pass(["connect", app_name, *ctx.args])


@app.command(context_settings=PASSTHROUGH)
def chat(ctx: typer.Context, prompt: str = typer.Argument(..., help="What to ask")):
    """Ask the swarm something and stream the answer."""
    _pass(["chat", prompt, *ctx.args])

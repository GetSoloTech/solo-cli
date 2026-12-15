"""`solo skills`: list, inspect, call and serve the deterministic skills in solo.skills."""

from __future__ import annotations

import json
import sys
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(help="100% deterministic physical AI skills (IK, trajectories, grasps, planning, safety).",
                  no_args_is_help=True)
console = Console()


def _load_json(text: Optional[str]) -> dict:
    if text is None:
        return {}
    raw = sys.stdin.read() if text == "-" else text
    try:
        value = json.loads(raw or "{}")
    except json.JSONDecodeError as exc:
        console.print(f"[red]Invalid JSON:[/red] {exc}")
        raise typer.Exit(2)
    if not isinstance(value, dict):
        console.print("[red]Arguments must be a JSON object.[/red]")
        raise typer.Exit(2)
    return value


@app.command("list")
def list_skills(category: Optional[str] = typer.Option(None, "--category", "-c", help="e.g. so101, kinematics")):
    """List skills by category."""
    from solo.skills import REGISTRY

    table = Table(title="Solo skills (deterministic)")
    table.add_column("Skill", style="cyan", no_wrap=True)
    table.add_column("Category", style="magenta")
    table.add_column("What it does")
    rows = [REGISTRY[n] for n in sorted(REGISTRY, key=lambda n: (REGISTRY[n].category, n))
            if not category or REGISTRY[n].category == category]
    for spec in rows:
        first = spec.description.replace("e.g.", "e\0g\0").split(". ")[0].replace("e\0g\0", "e.g.")
        table.add_row(spec.name, spec.category, first.rstrip("."))
    console.print(table)
    console.print(f"{len(rows)} skills. Run [bold]solo skills show <name>[/bold] for the schema.")


@app.command()
def show(name: str = typer.Argument(..., help="Skill name")):
    """Print a skill's card: schema, embodiments and examples."""
    from solo.skills import REGISTRY

    spec = REGISTRY.get(name)
    if spec is None:
        console.print(f"[red]No skill named {name!r}.[/red] Run [bold]solo skills list[/bold].")
        raise typer.Exit(1)
    print(json.dumps(spec.card(), indent=2))


@app.command()
def call(
    name: str = typer.Argument(..., help="Skill name"),
    args: Optional[str] = typer.Argument(None, help="JSON arguments, or '-' to read stdin"),
    compact: bool = typer.Option(False, "--compact", help="Canonical one-line JSON"),
):
    """Invoke a skill. Prints the envelope {skill, version, ok, result|error, digest}."""
    from solo.skills import canonical, invoke

    env = invoke(name, _load_json(args))
    print(canonical(env) if compact else json.dumps(env, indent=2, sort_keys=True))
    raise typer.Exit(0 if env["ok"] else 1)


@app.command()
def tools(category: Optional[str] = typer.Option(None, "--category", "-c")):
    """Print the skills as an OpenAI `tools` array for LLM function calling."""
    from solo.skills import tools as _tools

    print(json.dumps(_tools(None, category), indent=2))


@app.command()
def plan(
    text: str = typer.Argument(..., help="Planner text, e.g. 'move_above(red_cube)\\ngrasp(red_cube)'; '-' for stdin"),
    objects: Optional[str] = typer.Option(None, "--objects", help='JSON, e.g. {"red_cube": [0.2, 0.05, 0.0125]}'),
    state: Optional[str] = typer.Option(None, "--state", help="World state JSON from a previous run"),
    max_speed: Optional[float] = typer.Option(None, "--max-speed", help="Tip speed limit, m/s"),
):
    """Parse planner text into skill calls and execute them deterministically."""
    from solo.skills.server import run_plan

    body = {"plan": sys.stdin.read() if text == "-" else text}
    if objects:
        body["objects"] = _load_json(objects)
    if state:
        body["state"] = _load_json(state)
    out = run_plan(body, {"max_speed_mps": max_speed} if max_speed else None)
    print(json.dumps(out, indent=2, sort_keys=True))
    raise typer.Exit(0 if out["ok"] else 1)


@app.command()
def verify():
    """Run every example twice and print its digest. Same digests on every machine = deterministic."""
    from solo.skills import REGISTRY, invoke

    bad = 0
    for name in sorted(REGISTRY):
        for i, ex in enumerate(REGISTRY[name].examples):
            d1, d2 = invoke(name, ex)["digest"], invoke(name, ex)["digest"]
            bad += d1 != d2
            console.print(f"{'[green]ok [/green]' if d1 == d2 else '[red]BAD[/red]'} {name}[{i}] {d1}")
    raise typer.Exit(1 if bad else 0)


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", "--host"),
    port: int = typer.Option(8300, "--port", "-p"),
):
    """HTTP server: solo-router action backend on /act, plus /v1/skills, /v1/tools and /v1/tool_calls."""
    from solo.skills.server import serve as _serve

    _serve(host, port)


@app.command("router-config")
def router_config(
    merge: Optional[str] = typer.Option(None, "--merge", help="solo-router config to merge into (needs PyYAML)"),
    base_url: Optional[str] = typer.Option(None, "--base-url", help="Where `solo skills serve` runs"),
):
    """Print the solo-router overlay, or merge it into a router.yaml."""
    from solo.skills.router_config import merge_router_config, overlay_text

    if not merge:
        print(overlay_text())
        return
    try:
        import yaml
    except ImportError:
        console.print("[red]--merge needs PyYAML:[/red] pip install pyyaml")
        raise typer.Exit(1)
    with open(merge) as f:
        base = yaml.safe_load(f)
    print(yaml.safe_dump(merge_router_config(base, yaml.safe_load(overlay_text()), base_url),
                         sort_keys=False, width=110))

"""`solo workshops`: hands-on Physical AI modules (written lessons + scripts that drive solo-cli).

A module is a folder: workshop.json (metadata and steps), README.md (the lesson) and scripts/.
Modules ship inside the CLI (solo/workshops/), so their scripts always match the installed
commands. Solo Hub lists them too, and can serve modules newer than this CLI.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.markup import escape as esc

app = typer.Typer(help="Hands-on workshop modules: lessons plus scripts that run solo commands.", no_args_is_help=True)
console = Console()

RAW_BASE = "https://raw.githubusercontent.com/GetSoloTech/solo-cli/main/solo/workshops"


def _catalog(offline: bool = False) -> tuple[list[dict], str]:
    from solo.hub.catalog import fetch

    return fetch("workshops", offline=offline)


def _get(workshop_id: str, offline: bool = False) -> dict:
    items, _ = _catalog(offline)
    for w in items:
        if w["id"] == workshop_id:
            return w
    known = ", ".join(w["id"] for w in items)
    console.print(f"[red]No workshop '{esc(workshop_id)}'.[/] Available: {esc(known)}")
    raise typer.Exit(1)


def _bundled_dir(workshop_id: str):
    from solo.hub.catalog import workshops_root

    d = workshops_root() / workshop_id
    return d if (d / "workshop.json").is_file() else None


def _materialize(w: dict, dest: Path) -> Path:
    """Copy a module into dest: from the CLI's bundled copy, or download it from the Hub's file list."""
    src = _bundled_dir(w["id"])
    dest.mkdir(parents=True, exist_ok=True)
    if src is not None:
        for rel in w.get("files") or _bundled_files(w["id"]):
            target = dest / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((src / rel).read_bytes())
            if rel.startswith("scripts/"):
                target.chmod(0o755)
        return dest
    import requests

    base = w.get("files_base_url") or f"{RAW_BASE}/{w['id']}"
    for rel in w.get("files", []):
        resp = requests.get(f"{base}/{rel}", timeout=20)
        resp.raise_for_status()
        target = dest / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(resp.content)
        if rel.startswith("scripts/"):
            target.chmod(0o755)
    return dest


def _bundled_files(workshop_id: str) -> list[str]:
    src = _bundled_dir(workshop_id)
    out = []

    def walk(node, prefix=""):
        for child in sorted(node.iterdir(), key=lambda c: c.name):
            rel = f"{prefix}{child.name}"
            if child.is_dir():
                if child.name != "__pycache__":
                    walk(child, rel + "/")
            else:
                out.append(rel)

    walk(src)
    return out


def preview_lines(body: str) -> list[str]:
    """The lines worth showing before a step runs: no shebang, comments, `set -e` or docstrings."""
    out, in_doc = [], False
    for ln in body.splitlines():
        stripped = ln.strip()
        if stripped.startswith(('"""', "'''")):
            closes = len(stripped) > 3 and stripped.endswith(stripped[:3])
            in_doc = not in_doc and not closes
            continue
        if in_doc or not stripped or stripped.startswith("#") or stripped.startswith("set -"):
            continue
        out.append(ln)
    return out


def _command_for(script: Path) -> list[str]:
    if script.suffix == ".py":
        return [sys.executable, str(script)]
    bash = shutil.which("bash")
    if bash is None:
        raise RuntimeError("bash not found; run the commands in the script by hand: " + str(script))
    return [bash, str(script)]


@app.command("list")
def list_workshops(
    robot: Optional[str] = typer.Option(None, "--robot", "-r", help="Only modules for this robot (so101, yam, bi_yam, ...)"),
    offline: bool = typer.Option(False, "--offline", help="Use the modules bundled with this CLI"),
):
    """List workshop modules."""
    items, source = _catalog(offline)
    if robot:
        from solo.hub.catalog import find_robot

        match = find_robot(robot)
        slug = match["slug"] if match else robot
        items = [w for w in items if slug in w.get("robots", [])]
    # Two lines per module (id and facts, then the title) read well at any terminal width.
    console.print(f"[bold]Solo workshops[/] [dim]({source})[/]\n")
    for w in items:
        facts = [w.get("level", ""), f"~{w.get('duration_min', '?')} min", ", ".join(w.get("robots", []))]
        if w.get("models"):
            facts.append(", ".join(w["models"]))
        console.print(f"  [bold cyan]{esc(w['id'])}[/]  [dim]{esc(' · '.join(f for f in facts if f))}[/]")
        console.print(f"    {esc(w['title'])}\n")
    console.print("[dim]solo workshops show <id>  ·  solo workshops run <id>[/]")


@app.command()
def show(workshop_id: str = typer.Argument(..., help="Workshop id"),
         offline: bool = typer.Option(False, "--offline")):
    """Show a module's lesson and steps."""
    w = _get(workshop_id, offline)
    src = _bundled_dir(workshop_id)
    if src is not None:
        console.print(Markdown((src / "README.md").read_text(encoding="utf-8")))
        return
    console.print(f"[bold]{esc(w['title'])}[/]\n{esc(w.get('summary', ''))}\n")
    for n, step in enumerate(w.get("steps", []), 1):
        console.print(f"[bold]{n}. {esc(step['title'])}[/]  {esc(step.get('instructions', ''))}")


@app.command()
def get(
    workshop_id: str = typer.Argument(..., help="Workshop id"),
    directory: Optional[Path] = typer.Option(None, "--dir", "-d", help="Where to put it (default ./<id>)"),
    offline: bool = typer.Option(False, "--offline"),
):
    """Copy a module (lesson + scripts) into a folder you can edit."""
    w = _get(workshop_id, offline)
    dest = _materialize(w, directory or Path(workshop_id))
    console.print(f"✅ {esc(w['title'])}\n   → [bold]{esc(str(dest))}[/]: README.md (the lesson) and scripts/")


@app.command()
def run(
    workshop_id: str = typer.Argument(..., help="Workshop id"),
    step: Optional[int] = typer.Option(None, "--step", "-s", help="Run only this step (1-based)"),
    start: int = typer.Option(1, "--from", help="Start at this step"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Print each step's script without running it"),
    yes: bool = typer.Option(False, "--yes", "-y", help="Don't ask before each step"),
    offline: bool = typer.Option(False, "--offline"),
):
    """Walk through a module: explain each step, then run its script."""
    w = _get(workshop_id, offline)
    src = _bundled_dir(workshop_id)
    if src is not None:
        root = Path(str(src))
    else:
        root = _materialize(w, Path(os.path.expanduser("~/.solo/workshops")) / workshop_id)
    steps = w.get("steps", [])
    chosen = [step] if step else list(range(max(start, 1), len(steps) + 1))
    if any(n < 1 or n > len(steps) for n in chosen):
        console.print(f"[red]{workshop_id} has steps 1-{len(steps)}.[/]")
        raise typer.Exit(1)
    console.rule(f"[bold]{esc(w['title'])}")
    for n in chosen:
        s = steps[n - 1]
        script = root / s["script"]
        robot = " [yellow](robot connected)[/]" if s.get("needs_robot") else ""
        console.print(f"\n[bold cyan]Step {n}/{len(steps)}: {esc(s['title'])}[/]{robot}\n{esc(s.get('instructions', ''))}")
        lines = preview_lines(script.read_text(encoding="utf-8"))
        console.print("[dim]" + "\n".join(f"  {esc(ln)}" for ln in lines[:12]) + "[/]")
        if dry_run:
            continue
        if not yes:
            answer = typer.prompt("Run it? [Y]es / [s]kip / [q]uit", default="y").strip().lower()
            if answer.startswith("q"):
                raise typer.Exit(0)
            if answer.startswith("s"):
                continue
        try:
            code = subprocess.call(_command_for(script), cwd=os.getcwd())
        except RuntimeError as err:
            console.print(f"[red]{esc(str(err))}[/]")
            raise typer.Exit(1) from None
        if code != 0:
            console.print(f"[red]Step {n} exited with {code}.[/] Fix it, then: solo workshops run {workshop_id} --from {n}")
            raise typer.Exit(code)
    console.print(f"\n[bold green]Done.[/] Lesson: solo workshops show {workshop_id}")


@app.command("index", hidden=True)
def index(check: bool = typer.Option(False, "--check", help="Fail if index.json is out of date")):
    """Regenerate solo/workshops/index.json from the module manifests (for contributors)."""
    from solo.hub.catalog import workshops_root

    root = Path(str(workshops_root()))
    text = build_index(root)
    path = root / "index.json"
    if check:
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            console.print("[red]solo/workshops/index.json is stale; run `solo workshops index`.[/]")
            raise typer.Exit(1)
        console.print("index.json is up to date")
        return
    path.write_text(text, encoding="utf-8", newline="\n")
    console.print(f"wrote {path}")


def build_index(root: Path) -> str:
    """index.json: every manifest plus its file list, sorted by level then id."""
    order = {"beginner": 0, "intermediate": 1, "advanced": 2}
    workshops = []
    for d in sorted(p for p in root.iterdir() if (p / "workshop.json").is_file()):
        manifest = json.loads((d / "workshop.json").read_text(encoding="utf-8"))
        files = sorted(str(f.relative_to(d)).replace(os.sep, "/") for f in d.rglob("*")
                       if f.is_file() and "__pycache__" not in f.parts)
        manifest["files"] = files
        workshops.append(manifest)
    workshops.sort(key=lambda w: (order.get(w.get("level"), 9), w["id"]))
    return json.dumps({"version": 1, "workshops": workshops}, indent=2, ensure_ascii=False) + "\n"

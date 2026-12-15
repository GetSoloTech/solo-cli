"""`solo models`: models on Solo Hub (list, inspect, download, training status, finetune).

Serving a model is solo-router / solo-swarm's job now; this group manages the assets.
"""

from __future__ import annotations

from typing import Optional

import typer
from rich.console import Console
from rich.markup import escape as esc
from rich.table import Table

from solo.commands import finetune as _ft

app = typer.Typer(help="Models on Solo Hub: list, show, download, status and finetune.", no_args_is_help=True)
console = Console()

finetune_app = typer.Typer(help="Synthetic data and LoRA finetuning (StarfishData + unsloth).", no_args_is_help=True)
finetune_app.command("gen")(_ft.gen)
finetune_app.command("status")(_ft.status)
finetune_app.command("download")(_ft.download)
finetune_app.command("run")(_ft.run)
app.add_typer(finetune_app, name="finetune")

VISIBILITIES = ("PUBLIC", "PRIVATE", "INTERNAL")


def _client():
    from solo.hub.client import SoloHubClient

    return SoloHubClient()


def _hub_errors():
    from solo.hub.errors import SoloAuthError, SoloHubError

    return SoloAuthError, SoloHubError


def model_rows(payload: dict) -> list[tuple[str, str, str]]:
    """(org/name, tags, updated) rows from GET /api/v1/internal/models."""
    rows = []
    for item in payload.get("items", []):
        org = (item.get("organization") or {}).get("name") or "?"
        tags = ", ".join(t.get("name", "") for t in item.get("tags", []))
        rows.append((f"{org}/{item.get('name', '?')}", tags, (item.get("updatedAt") or "")[:10]))
    return rows


@app.command("list")
def list_models(
    search: Optional[str] = typer.Option(None, "--search", "-q", help="Filter by name"),
    visibility: str = typer.Option("PUBLIC", "--visibility", "-v", help="PUBLIC, PRIVATE (your org) or INTERNAL"),
    page: int = typer.Option(1, "--page"),
    limit: int = typer.Option(25, "--limit"),
):
    """List models on Solo Hub."""
    visibility = visibility.upper()
    if visibility not in VISIBILITIES:
        console.print(f"[red]--visibility must be one of {', '.join(VISIBILITIES)}[/]")
        raise typer.Exit(2)
    auth_error, hub_error = _hub_errors()
    try:
        payload = _client().list_models(page=page, limit=limit, model_type=visibility, search=search)
    except (auth_error, hub_error) as err:
        console.print(f"[red]{esc(str(err))}[/]")
        raise typer.Exit(1) from None
    table = Table(title=f"Solo Hub models · {visibility.lower()} · page {page}")
    for col in ("model", "tags", "updated"):
        table.add_column(col)
    for row in model_rows(payload):
        table.add_row(*(esc(cell) for cell in row))
    console.print(table)
    total = payload.get("totalCount")
    if total is not None and page * limit < total:
        console.print(f"[dim]{total} models; next: solo models list --page {page + 1}[/]")
    console.print("[dim]solo models show <org/model>  ·  solo models download <org/model>[/]")


@app.command()
def show(model: str = typer.Argument(..., help="org/model_name")):
    """Model card: type, framework, size, license and status."""
    from solo.hub import parse_solo_ref

    name = parse_solo_ref(model).split("/", 1)[-1]
    auth_error, hub_error = _hub_errors()
    try:
        info = _client().get_model_info(name)
    except (auth_error, hub_error) as err:
        console.print(f"[red]{esc(str(err))}[/]")
        raise typer.Exit(1) from None
    table = Table(show_header=False, box=None, padding=(0, 2))
    for key, label in (("name", "Model"), ("description", "About"), ("modelType", "Type"), ("framework", "Framework"),
                       ("parameters", "Parameters"), ("modelSize", "Size"), ("license", "License"),
                       ("status", "Status"), ("version", "Version")):
        if info.get(key) not in (None, ""):
            table.add_row(f"[bold]{label}[/]", esc(str(info[key])))
    console.print(table)


@app.command()
def download(
    model: str = typer.Argument(..., help="'org/model_name' or 'solo:org/model_name'"),
    local_dir: Optional[str] = typer.Option(None, "--local-dir", "-d", help="Download into this folder instead of the cache"),
):
    """Download a model from Solo Hub (needs `solo login`)."""
    from solo.commands.download import download as _download

    _download(model, local_dir=local_dir)


@app.command()
def status(model: str = typer.Argument(..., help="org/model_name")):
    """Training status of a model on Solo Hub."""
    from solo.commands.model_status import model_status

    model_status(model)

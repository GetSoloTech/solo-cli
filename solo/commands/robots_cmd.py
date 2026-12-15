"""`solo robots`: the robots solo-cli drives, with their models, skills and workshops (from Solo Hub)."""

from __future__ import annotations


import typer
from rich.console import Console
from rich.markup import escape as esc
from rich.table import Table

app = typer.Typer(help="Robots on Solo Hub: supported models, skills and workshops for each.", no_args_is_help=True)
console = Console()


@app.command("list")
def list_robots(offline: bool = typer.Option(False, "--offline", help="Use the list bundled with this CLI")):
    """List robots."""
    from solo.hub.catalog import fetch

    robots, source = fetch("robots", offline=offline)
    table = Table(title=f"Robots ({source})")
    for col in ("slug", "name", "kind", "solo robo", "policies"):
        table.add_column(col)
    for r in robots:
        drive = esc(", ".join(r.get("cli_types", []))) or "[dim]Hub only[/]"
        table.add_row(esc(r["slug"]), esc(r["name"]), esc(r.get("kind", "")), drive, esc(", ".join(r.get("policies", []))))
    console.print(table)
    console.print("[dim]solo robots show <slug>[/]")


@app.command()
def show(
    robot: str = typer.Argument(..., help="Robot slug or `solo robo` type, e.g. so101, yam, bi_yam"),
    offline: bool = typer.Option(False, "--offline"),
):
    """Everything for one robot: policies to train, skill packs and workshop modules."""
    from solo.hub.catalog import fetch, find_robot

    robots, _ = fetch("robots", offline=offline)
    r = find_robot(robot, robots)
    if r is None:
        console.print(f"[red]Unknown robot '{esc(robot)}'.[/] Try: {', '.join(x['slug'] for x in robots)}")
        raise typer.Exit(1)
    console.print(f"[bold]{esc(r['name'])}[/]  ({esc(r.get('kind', ''))})\n{esc(r.get('summary', ''))}\n")
    if r.get("cli_types"):
        console.print(f"[bold]solo robo types:[/] {', '.join(r['cli_types'])}")
    if r.get("policies"):
        console.print(f"[bold]Policies (solo robo --train):[/] {', '.join(r['policies'])}")

    skills = r.get("skills")
    if skills is None:  # bundled robots: derive from the skill registry's embodiments
        from solo.skills import REGISTRY

        keys = {r["slug"], *r.get("cli_types", []), r.get("kind", "").replace(" ", "_")}
        specific = {s.category for s in REGISTRY.values() if keys & set(s.embodiments)}
        general = {s.category for s in REGISTRY.values() if "*" in s.embodiments} - specific
        skills = sorted(specific)
        if general:
            skills.append(f"+ {len(general)} packs for any robot")
    if skills:
        console.print(f"[bold]Skill packs:[/] {esc(', '.join(skills))}  [dim](solo skills list)[/]")

    workshops, _ = fetch("workshops", offline=offline)
    mine = [w for w in workshops if r["slug"] in w.get("robots", [])]
    if mine:
        console.print("[bold]Workshops:[/]")
        for w in mine:
            console.print(f"  [bold cyan]{esc(w['id'])}[/]  [dim]{esc(w.get('level', ''))} · ~{w.get('duration_min', '?')} min[/]")
            console.print(f"    {esc(w['title'])}")
    if mine:
        console.print(f"\nStart with: [bold]solo workshops run {mine[0]['id']}[/]")
    console.print(f"[dim]https://hub.getsolo.tech/robots#{r['slug']}[/]")

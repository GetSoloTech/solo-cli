"""Where the model-serving commands went.

solo-cli used to start Ollama / vLLM / llama.cpp servers. solo-router (Python router) and solo-swarm
(its Rust node: local engines, BYOK providers, the shared swarm and Solo Hub credits) do that now, so
these commands print the equivalent and exit 2 (a script that relied on them fails loudly).
"""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel

console = Console()

ROUTER_DOCS = "https://github.com/ddiddi/solo-router"

ENGINES = {"ollama": "ollama", "vllm": "vllm", "llama.cpp": "llamacpp", "llamacpp": "llamacpp", "sglang": "sglang"}

# command -> (one-line reason, replacement commands)
MOVED: dict[str, tuple[str, list[str]]] = {
    "serve": (
        "Model serving moved to solo-swarm, which launches the engine, routes to it and can share it.",
        [
            "solo-swarm local launch {engine} --model {model}",
            "solo swarm join --engine {engine}   # share it; API on :8899",
            "solo swarm install                  # if solo-swarm is missing",
        ],
    ),
    "status": (
        "Server status moved to the swarm node. Model training status is `solo models status <org/model>`.",
        ["solo swarm status", "solo-swarm credits"],
    ),
    "stop": ("Engines and the node are managed by solo-swarm now.", ["solo swarm leave"]),
    "test": (
        "Inference smoke tests moved to solo-router.",
        ['solo swarm chat "say hello"', 'solo-router run "say hello"'],
    ),
    "list": (
        "Local engine models are listed by the node and solo-router; Hub models by `solo models list`.",
        ["curl -s http://127.0.0.1:8899/v1/models   # models the local node can serve", "solo-router models",
         "solo models list                          # models on Solo Hub"],
    ),
    "benchmark": (
        "Throughput benchmarks moved to solo-swarm.",
        ["solo-swarm bench --nodes 8 --pieces 2000 --tokens 32"],
    ),
}


def replacement(command: str, engine: str | None = None, model: str | None = None) -> list[str]:
    _, lines = MOVED[command]
    eng = ENGINES.get((engine or "vllm").lower(), engine or "vllm")
    out = [ln.format(engine=eng, model=model or "<hf-repo-or-model>") for ln in lines]
    # Line the "# ..." comments up in one column, whatever the engine name's length.
    split = [ln.split("  # ", 1) if "  # " in ln else [ln] for ln in out]
    width = max((len(parts[0].rstrip()) for parts in split if len(parts) == 2), default=0)
    return [f"{parts[0].rstrip():<{width}}   # {parts[1]}" if len(parts) == 2 else parts[0] for parts in split]


def moved(command: str, engine: str | None = None, model: str | None = None) -> None:
    import typer

    reason, _ = MOVED[command]
    body = "\n".join(
        [reason, "", "pip install solo-router    # Python router; solo-swarm: see the repo", "",
         *replacement(command, engine, model), "", f"[dim]{ROUTER_DOCS}[/]"]
    )
    console.print(Panel(body, title=f"`solo {command}` moved to solo-router", border_style="yellow"))
    raise typer.Exit(2)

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
            "solo-swarm local detect --add          # or register an engine that's already running",
            "solo-swarm node                        # OpenAI-compatible API on http://127.0.0.1:8899",
        ],
    ),
    "status": (
        "Server status moved to solo-swarm's node API. Model training status is `solo models status <org/model>`.",
        ["curl -s http://127.0.0.1:8899/v1/swarm/status", "solo-swarm credits"],
    ),
    "stop": (
        "Engines and the node are managed by solo-swarm: stop the node with Ctrl+C in its terminal.",
        ["solo-swarm local engines                # the engines it can launch and stop with the node"],
    ),
    "test": (
        "Inference smoke tests moved to solo-router.",
        ['solo-swarm chat "say hello"', 'solo-router run "say hello"'],
    ),
    "list": (
        "Local engine models are listed by solo-swarm; Hub models by `solo models list`.",
        ["curl -s http://127.0.0.1:8899/v1/models   # models the local node can serve", "solo-router models", "solo models list                          # models on Solo Hub"],
    ),
    "benchmark": (
        "Throughput benchmarks moved to solo-swarm.",
        ["solo-swarm bench --nodes 8 --pieces 2000 --tokens 32"],
    ),
}


def replacement(command: str, engine: str | None = None, model: str | None = None) -> list[str]:
    _, lines = MOVED[command]
    eng = ENGINES.get((engine or "vllm").lower(), engine or "vllm")
    return [ln.format(engine=eng, model=model or "<hf-repo-or-model>") for ln in lines]


def moved(command: str, engine: str | None = None, model: str | None = None) -> None:
    import typer

    reason, _ = MOVED[command]
    body = "\n".join(
        [reason, "", "pip install solo-router    # Python router; solo-swarm: see the repo", "",
         *replacement(command, engine, model), "", f"[dim]{ROUTER_DOCS}[/]"]
    )
    console.print(Panel(body, title=f"`solo {command}` moved to solo-router", border_style="yellow"))
    raise typer.Exit(2)

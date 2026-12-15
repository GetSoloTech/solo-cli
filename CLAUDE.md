# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Solo CLI is a Python CLI tool for Physical AI: robotics operations (motor setup, calibration, teleoperation, recording, training, policy inference) and managing robot assets on Solo Hub (robots, models, skills, workshops). LLM/VLM serving and routing are NOT here: they live in solo-router / solo-swarm (https://github.com/ddiddi/solo-router). The old `serve`/`status`/`stop`/`test`/`list`/`benchmark` commands are hidden stubs in `solo/commands/moved.py` that print the replacement and exit 2.

## Development Setup

```bash
# Prerequisites: Git LFS, uv package manager
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e .
```

## Common Commands

```bash
# Run the CLI
solo

# Interactive setup (HuggingFace + Solo Hub login, hardware check, robot type; saves ~/.solo/config.json)
solo setup

# Linting/formatting (no config files - uses defaults)
black solo/
isort solo/

# Tests (tests/cli and tests/skills need no robot, GPU or network)
pytest
python -m pytest tests/cli tests/skills

# After changing a workshop manifest
solo workshops index        # regenerates solo/workshops/index.json (CI runs --check)
```

## Architecture

**CLI Framework:** Typer with Rich for terminal UI. Entry point is `solo/cli.py`.

**Lazy-loaded commands:** All CLI commands in `solo/commands/` are imported inside function bodies in `cli.py` for startup performance. Follow this pattern when adding new commands.

**Key modules:**

- `solo/cli.py` - Typer command definitions (lazy imports from commands/)
- `solo/main.py` - Setup wizard logic (HuggingFace, hardware check, robot type, Solo Hub login)
- `solo/commands/` - Command implementations; sub-apps `robots_cmd.py`, `models.py`, `skills.py`, `workshops.py`
- `solo/commands/moved.py` - Stubs for the serving commands that moved to solo-router
- `solo/commands/swarm.py` - `solo swarm` sub-app: wraps the solo-swarm binary (ddiddi/solo-router `swarm/`); pure helpers are tested in `tests/swarm/`
- `solo/hub/` - Solo Hub integration (auth via device code flow, API client, model caching)
- `solo/hub/catalog.py` - Robots / skills / workshops: `GET /api/v1/{kind}` on the Hub, bundled copy as offline fallback
- `solo/workshops/<id>/` - Workshop modules: `workshop.json`, `README.md` (lesson), `scripts/NN_*.sh|py` that call `solo`
- `solo/utils/hardware.py` - Hardware detection (CPU, GPU - NVIDIA/AMD/Apple Silicon, memory)
- `solo/config/` - YAML defaults (`config.yaml`) + user JSON config (`~/.solo/config.json`)
- `solo/commands/robots/lerobot/` - LeRobot robotics integration (calibration, teleop, recording, training, inference)
- `solo/mcp/` - Domain-specific Model Context Protocol implementations (agriculture, education, healthcare, etc.)

**Workshops:** scripts must only call visible `solo` commands with real flags; `tests/cli/test_workshops.py` runs each script under bash with a recording stub and parses every call through the Click tree. Keep step scripts numbered in step order.

**Multi-platform support:** Hardware detection adapts to CUDA (NVIDIA), HIP (AMD), Metal (Apple Silicon), and CPU-only environments (training and policy inference).

**Configuration:** Two-tier system - YAML defaults in `solo/config/config.yaml`, user settings in `~/.solo/config.json`.

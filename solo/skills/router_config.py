"""The solo-router overlay that registers Solo skills as a deterministic action backend."""

from __future__ import annotations

import json
from importlib import resources


def overlay_text() -> str:
    return resources.files("solo.skills").joinpath("router.yaml").read_text(encoding="utf-8")


def merge_router_config(base: dict, overlay: dict, base_url: str | None = None) -> dict:
    """Add the skills intent, model and decision to a solo-router config (idempotent)."""
    out = json.loads(json.dumps(base))
    intents = out.setdefault("signals", {}).setdefault("intent", {})
    intents["skill"] = overlay["signals"]["intent"]["skill"]  # last key: ties go to earlier intents
    for key in ("models", "decisions"):
        names = {m["name"] for m in overlay[key]}
        out[key] = [m for m in out.get(key, []) if m["name"] not in names] + json.loads(json.dumps(overlay[key]))
    if base_url:
        for m in out["models"]:
            if m["name"] == "solo-skills":
                m["base_url"] = base_url
    return out

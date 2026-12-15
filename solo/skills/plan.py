"""Parse an LLM planner's text into skill calls, deterministically.

Accepted call forms, one or more per line (anything else on the line is ignored):

    move_above(red_cube)                 -> {"object": "red_cube"}   (one bare identifier)
    lift()                               -> {}
    astar_grid({"grid": ["..."], ...})   -> the JSON object as arguments
    pid_step(setpoint=1.0, measurement=0.2, dt=0.02)   -> keyword arguments (JSON values)

Lines inside ``` fences are read the same way. Names are matched case-insensitively against
the registry. Unknown names are reported in `errors` (when they look like calls: they contain
an underscore or start the line), never guessed or mapped to a similar skill.
"""

from __future__ import annotations

import json
import re

from .core import REGISTRY

_CALL = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*\(")
_LEAD = re.compile(r"^\s*(?:[-*>]|\d+[.)])?\s*$")  # nothing but list markers before a call
_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_ ]*$")
MAX_CALLS = 256


def _split_args(text: str) -> list[str]:
    """Split on top-level commas (outside brackets and strings)."""
    parts, depth, buf, quote = [], 0, [], None
    for ch in text:
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if "".join(buf).strip():
        parts.append("".join(buf).strip())
    return parts


def _match_paren(text: str, start: int) -> int:
    depth, quote = 0, None
    for i in range(start, len(text)):
        ch = text[i]
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
    return -1


def parse_args(inner: str) -> dict:
    inner = inner.strip()
    if not inner:
        return {}
    if inner.startswith("{"):
        value = json.loads(inner)
        if not isinstance(value, dict):
            raise ValueError("JSON arguments must be an object")
        return value
    parts = _split_args(inner)
    if len(parts) == 1 and "=" not in parts[0] and _IDENT.match(parts[0].strip("\"'")):
        return {"object": re.sub(r"\s+", "_", parts[0].strip("\"'").strip()).lower()}
    out = {}
    for part in parts:
        if "=" not in part:
            raise ValueError(f"cannot read argument {part!r}; use name=value or a JSON object")
        key, raw = part.split("=", 1)
        raw = raw.strip()
        try:
            out[key.strip()] = json.loads(raw)
        except json.JSONDecodeError:
            out[key.strip()] = raw.strip("\"'")
    return out


def parse_plan(text: str, allowed: set[str] | None = None) -> dict:
    """Return {"calls": [{"skill", "args", "line"}], "errors": [{"line", "text", "error"}]}."""
    names = {n.lower(): n for n in REGISTRY}
    calls, errors = [], []
    for lineno, line in enumerate(text.splitlines(), start=1):
        pos = 0
        while True:
            m = _CALL.search(line, pos)
            if not m:
                break
            end = _match_paren(line, m.end() - 1)
            if end < 0:
                errors.append({"line": lineno, "text": line.strip(), "error": "unbalanced parentheses"})
                break
            pos = end + 1
            name = names.get(m.group(1).lower())
            if name is None or (allowed is not None and name not in allowed):
                if m.group(1).lower() in names or "_" in m.group(1) or _LEAD.match(line[:m.start()]):
                    errors.append({"line": lineno, "text": line[m.start():end + 1],
                                   "error": f"skill {m.group(1)!r} is not available"})
                continue
            try:
                args = parse_args(line[m.end():end])
            except (ValueError, json.JSONDecodeError) as exc:
                errors.append({"line": lineno, "text": line[m.start():end + 1], "error": str(exc)})
                continue
            calls.append({"skill": name, "args": args, "line": lineno})
            if len(calls) >= MAX_CALLS:
                errors.append({"line": lineno, "text": "", "error": f"plan truncated at {MAX_CALLS} calls"})
                return {"calls": calls, "errors": errors}
    return {"calls": calls, "errors": errors}

"""The determinism contract, the skill registry and the invoke path.

A skill is a pure function from a JSON object to a JSON object. Every skill:

- reads nothing but its arguments: no clock, no random numbers, no files, no network,
  no environment variables, no hidden state between calls;
- validates its arguments against a JSON schema before running;
- runs in bounded time (every loop has an explicit cap);
- returns numbers quantized to QUANT_DECIMALS so results are byte-identical across
  CPUs and Python versions;
- fails with a structured SkillError whose code and message are themselves deterministic.

`invoke()` wraps every call in an envelope with a SHA-256 digest of the canonical
request and result, so a caller (or solo-router) can prove two runs did the same thing.
"""

from __future__ import annotations

import hashlib
import json
import math
from dataclasses import dataclass, field
from typing import Any, Callable

QUANT_DECIMALS = 9
CONTRACT_VERSION = "1"


class SkillError(Exception):
    """A deterministic, structured failure. `code` is machine-readable."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


@dataclass(frozen=True)
class Skill:
    name: str
    fn: Callable[..., dict]
    description: str
    params: dict  # JSON schema for the arguments object
    category: str
    version: str = "1.0.0"
    embodiments: tuple[str, ...] = ("*",)
    examples: tuple[dict, ...] = field(default_factory=tuple)

    def tool(self) -> dict:
        """OpenAI-compatible tool definition, for LLM function calling."""
        return {"type": "function",
                "function": {"name": self.name, "description": self.description, "parameters": self.params}}

    def card(self) -> dict:
        return {"name": self.name, "version": self.version, "category": self.category,
                "description": self.description, "embodiments": list(self.embodiments),
                "parameters": self.params, "examples": list(self.examples), "deterministic": True}


REGISTRY: dict[str, Skill] = {}


def skill(name: str, *, description: str, params: dict, category: str, version: str = "1.0.0",
          embodiments: tuple[str, ...] = ("*",), examples: tuple[dict, ...] = ()):
    """Register a function as a skill. The function receives validated keyword arguments."""

    def deco(fn: Callable[..., dict]) -> Callable[..., dict]:
        if name in REGISTRY:
            raise ValueError(f"duplicate skill {name!r}")
        schema = {"type": "object", "additionalProperties": False, **params}
        REGISTRY[name] = Skill(name, fn, description, schema, category, version, embodiments, tuple(examples))
        return fn

    return deco


# --------------------------------------------------------------------------- quantization


def quantize(value: Any) -> Any:
    """Round every float to QUANT_DECIMALS, map -0.0 to 0.0, reject NaN and infinity."""
    if isinstance(value, bool) or value is None or isinstance(value, (str, int)):
        return value
    if isinstance(value, float):
        if not math.isfinite(value):
            raise SkillError("non_finite", "result contains NaN or infinity")
        q = round(value, QUANT_DECIMALS)
        return 0.0 if q == 0 else q
    if isinstance(value, dict):
        return {str(k): quantize(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [quantize(v) for v in value]
    raise SkillError("bad_result_type", f"unsupported result type {type(value).__name__}")


def numbers_as_floats(value: Any) -> Any:
    """Map every int (not bool) to float, so 1 and 1.0 in a request digest identically."""
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int):
        return float(value)
    if isinstance(value, dict):
        return {k: numbers_as_floats(v) for k, v in value.items()}
    if isinstance(value, list):
        return [numbers_as_floats(v) for v in value]
    return value


def canonical(obj: Any) -> str:
    """Canonical JSON: sorted keys, no whitespace, ASCII only."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False)


def digest(obj: Any) -> str:
    return hashlib.sha256(canonical(obj).encode("ascii")).hexdigest()


# --------------------------------------------------------------------------- validation

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "null": lambda v: v is None,
}


def validate(value: Any, schema: dict, path: str = "args") -> None:
    """Validate against the JSON-schema subset the skills use. Raises SkillError('invalid_args')."""

    def fail(msg: str):
        raise SkillError("invalid_args", f"{path}: {msg}")

    t = schema.get("type")
    if isinstance(t, list):
        matches = [x for x in t if _TYPES[x](value)]
        if not matches:
            fail(f"expected one of {t}")
        t = matches[0]
    elif t and not _TYPES[t](value):
        fail(f"expected {t}")
    if isinstance(value, float) and not math.isfinite(value):
        fail("must be finite")
    if "enum" in schema and value not in schema["enum"]:
        fail(f"must be one of {schema['enum']}")
    if t in ("number", "integer"):
        if "minimum" in schema and value < schema["minimum"]:
            fail(f"must be >= {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            fail(f"must be <= {schema['maximum']}")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            fail(f"must be > {schema['exclusiveMinimum']}")
    if t == "string" and "maxLength" in schema and len(value) > schema["maxLength"]:
        fail(f"longer than {schema['maxLength']}")
    if t == "array":
        if "minItems" in schema and len(value) < schema["minItems"]:
            fail(f"needs at least {schema['minItems']} items")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            fail(f"allows at most {schema['maxItems']} items")
        if "items" in schema:
            for i, item in enumerate(value):
                validate(item, schema["items"], f"{path}[{i}]")
    if t == "object":
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                fail(f"missing required {key!r}")
        for key in sorted(value):
            if key in props:
                validate(value[key], props[key], f"{path}.{key}")
            elif schema.get("additionalProperties") is False:
                fail(f"unknown property {key!r}")
            elif isinstance(schema.get("additionalProperties"), dict):
                validate(value[key], schema["additionalProperties"], f"{path}.{key}")


def _defaults(args: dict, schema: dict) -> dict:
    out = dict(args)
    for key, prop in schema.get("properties", {}).items():
        if key not in out and "default" in prop:
            out[key] = json.loads(json.dumps(prop["default"]))  # deep copy
    return out


# --------------------------------------------------------------------------- invoke


def invoke(name: str, args: dict | None = None) -> dict:
    """Run a skill and return the envelope:

    {"skill", "version", "ok", "result" | "error", "digest"}

    The digest covers skill name, version, the arguments after defaults (numbers compared by
    value, so 1 and 1.0 are the same request) and the result, so the same call always produces
    the same digest on any machine.
    """
    args = {} if args is None else args
    spec = REGISTRY.get(name)
    if spec is None:
        env = {"skill": name, "version": None, "ok": False,
               "error": {"code": "unknown_skill", "message": f"no skill named {name!r}"}}
        env["digest"] = digest({"contract": CONTRACT_VERSION, **env, "args": None})
        return env
    try:
        if not isinstance(args, dict):
            raise SkillError("invalid_args", "args: expected object")
        validate(args, spec.params)
        full = _defaults(args, spec.params)
        result = quantize(spec.fn(**full))
        body = {"ok": True, "result": result}
    except SkillError as exc:
        full = args if isinstance(args, dict) else None
        body = {"ok": False, "error": {"code": exc.code, "message": exc.message}}
    env = {"skill": spec.name, "version": spec.version, **body}
    env["digest"] = digest({"contract": CONTRACT_VERSION, "skill": spec.name, "version": spec.version,
                            "args": numbers_as_floats(quantize(full)) if full is not None else None, **body})
    return env


def tools(names: list[str] | None = None, category: str | None = None) -> list[dict]:
    """OpenAI `tools` array for every skill (or a subset), sorted by name."""
    out = []
    for name in sorted(REGISTRY):
        spec = REGISTRY[name]
        if names is not None and name not in names:
            continue
        if category is not None and spec.category != category:
            continue
        out.append(spec.tool())
    return out

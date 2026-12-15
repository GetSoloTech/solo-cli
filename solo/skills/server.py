"""HTTP server for Solo skills (`solo skills serve`). Standard library only, so it runs on the robot.

Endpoints
---------
GET  /health                 liveness, skill count, contract version
GET  /v1/skills              every skill card (schema, category, embodiments, examples)
GET  /v1/skills/<name>       one skill card
GET  /v1/tools               OpenAI `tools` array (?category=so101 to filter, ?names=a,b)
POST /v1/skills/<name>       body = arguments -> envelope {skill, version, ok, result|error, digest}
POST /v1/invoke              {"skill": ..., "args": {...}} -> envelope
POST /v1/plan                {"plan": "<planner text>", "objects": {...}, ...} -> executes the calls
POST /v1/tool_calls          {"tool_calls": [OpenAI tool calls]} -> {"messages": [role=tool messages]}
POST /act                    solo-router policy contract: {instruction, observation, guardrails} -> action
"""

from __future__ import annotations

import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from . import __version__
from .core import CONTRACT_VERSION, REGISTRY, canonical, invoke, tools
from .plan import parse_plan
from .library.so101 import TASK_SKILLS

MAX_BODY = 4 * 1024 * 1024
DEFAULT_SPEED = 0.15
_STOP = re.compile(r"^\s*(stop|halt|freeze|abort)\s*[!.]*\s*$|\bemergency\b|\be-?stop\b", re.I)


def run_plan(body: dict, guardrails: dict | None = None) -> dict:
    """Execute planner text. SO-101 task skills run as one stateful plan; other calls run in order."""
    text = body.get("plan") or body.get("instruction") or ""
    parsed = parse_plan(text)
    calls, errors = parsed["calls"], parsed["errors"]
    if not calls:
        return {"ok": False, "calls": 0, "parse_errors": errors,
                "action": {"type": "hold", "hold_position": True,
                           "reason": "no deterministic skill call found; holding instead of guessing"}}
    if all(c["skill"] in TASK_SKILLS for c in calls):
        speed = body.get("max_speed", DEFAULT_SPEED)
        cap = (guardrails or {}).get("max_speed_mps")
        if isinstance(cap, (int, float)) and not isinstance(cap, bool):
            speed = min(speed, cap)
        args = {"calls": [{"skill": c["skill"], "args": {"object": c["args"]["object"]} if c["args"].get("object")
                           else {}} for c in calls],
                "objects": body.get("objects") or {}, "max_speed": speed}
        for key in ("state", "containers", "hz", "enforce_limits"):
            if key in body:
                args[key] = body[key]
        env = invoke("so101_execute_plan", args)
        if env["ok"]:
            action = env["result"]["action"]
        else:
            action = {"type": "hold", "hold_position": True, "reason": env["error"]["message"]}
        return {"ok": env["ok"] and env["result"]["completed"], "calls": len(calls), "parse_errors": errors,
                "envelope": env, "action": action}
    results = [invoke(c["skill"], c["args"]) for c in calls]
    ok = all(r["ok"] for r in results)
    action = {"type": "skill_results", "results": results}
    for r in results:  # a stop anywhere in the plan wins
        if r["ok"] and isinstance(r["result"].get("action"), dict) and r["result"]["action"].get("type") == "stop":
            action = r["result"]["action"]
    if not ok:
        first = next(r for r in results if not r["ok"])
        action = {"type": "hold", "hold_position": True, "reason": f"{first['skill']}: {first['error']['message']}",
                  "results": results}
    return {"ok": ok, "calls": len(calls), "parse_errors": errors, "results": results, "action": action}


def act(body: dict) -> dict:
    """solo-router `/v1/actions` forwards {instruction, observation, guardrails} here."""
    instruction = body.get("instruction") or ""
    obs = body.get("observation") or {}
    guardrails = body.get("guardrails") or {}
    if not isinstance(obs, dict):
        obs = {}
    if _STOP.search(instruction) or obs.get("estop"):
        env = invoke("emergency_stop", {"reason": "stop requested"})
        return {**env["result"]["action"], "solo_skills": {"skill": "emergency_stop", "digest": env["digest"]}}
    if isinstance(obs.get("skill"), str):
        args = obs.get("args") or {}
        if obs["skill"] in TASK_SKILLS or obs["skill"] == "so101_execute_plan":
            cap = guardrails.get("max_speed_mps")
            if isinstance(cap, (int, float)) and not isinstance(cap, bool):
                args = {**args, "max_speed": min(args.get("max_speed", DEFAULT_SPEED), cap)}
        env = invoke(obs["skill"], args)
        if not env["ok"]:
            return {"type": "hold", "hold_position": True, "reason": env["error"]["message"],
                    "solo_skills": {"skill": env["skill"], "digest": env["digest"], "error": env["error"]}}
        action = env["result"].get("action") if isinstance(env["result"].get("action"), dict) else None
        action = action or {"type": "skill_result", "result": env["result"]}
        return {**action, "solo_skills": {"skill": env["skill"], "digest": env["digest"]}}
    out = run_plan({**{k: v for k, v in obs.items() if k != "plan"}, "plan": obs.get("plan") or instruction},
                   guardrails)
    meta = {"calls": out["calls"], "parse_errors": out["parse_errors"]}
    if "envelope" in out:
        meta["digest"] = out["envelope"]["digest"]
        meta["skill"] = "so101_execute_plan"
        if out["envelope"]["ok"]:
            res = out["envelope"]["result"]
            meta.update(state=res["state"], objects=res["objects"], steps=res["steps"], completed=res["completed"])
    return {**out["action"], "solo_skills": meta}


def tool_calls(body: dict) -> dict:
    """Execute OpenAI-style tool calls and return the `tool` messages to append to the chat."""
    messages = []
    for call in body.get("tool_calls") or []:
        fn = call.get("function") or {}
        raw = fn.get("arguments") or "{}"
        try:
            args = json.loads(raw) if isinstance(raw, str) else raw
        except json.JSONDecodeError as exc:
            env = {"skill": fn.get("name"), "ok": False, "error": {"code": "invalid_json", "message": str(exc)}}
        else:
            env = invoke(fn.get("name", ""), args)
        messages.append({"role": "tool", "tool_call_id": call.get("id"), "name": fn.get("name"),
                         "content": canonical(env)})
    return {"messages": messages}


class Handler(BaseHTTPRequestHandler):
    server_version = f"solo-skills/{__version__}"
    quiet = False

    def log_message(self, fmt, *args):  # noqa: D401
        if not self.quiet:
            super().log_message(fmt, *args)

    def _send(self, code: int, payload) -> None:
        data = canonical(payload).encode("ascii")
        self.send_response(code)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.send_header("access-control-allow-origin", "*")
        if isinstance(payload, dict) and payload.get("digest"):
            self.send_header("x-solo-skills-digest", payload["digest"])
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        n = int(self.headers.get("content-length") or 0)
        if n > MAX_BODY:
            raise ValueError("request body too large")
        raw = self.rfile.read(n) if n else b"{}"
        body = json.loads(raw or b"{}")
        if not isinstance(body, dict):
            raise ValueError("request body must be a JSON object")
        return body

    def do_OPTIONS(self):  # noqa: N802
        self.send_response(204)
        self.send_header("access-control-allow-origin", "*")
        self.send_header("access-control-allow-methods", "GET, POST, OPTIONS")
        self.send_header("access-control-allow-headers", "content-type")
        self.end_headers()

    def do_GET(self):  # noqa: N802
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path == "/health":
            return self._send(200, {"status": "ok", "skills": len(REGISTRY), "contract": CONTRACT_VERSION,
                                    "version": __version__})
        if url.path == "/v1/skills":
            return self._send(200, {"skills": [REGISTRY[n].card() for n in sorted(REGISTRY)]})
        if url.path.startswith("/v1/skills/"):
            spec = REGISTRY.get(url.path.rsplit("/", 1)[1])
            return self._send(200, spec.card()) if spec else self._send(404, {"error": "unknown skill"})
        if url.path == "/v1/tools":
            names = q["names"][0].split(",") if "names" in q else None
            cat = q["category"][0] if "category" in q else None
            return self._send(200, {"tools": tools(names, cat)})
        self._send(404, {"error": f"no route {url.path}"})

    def do_POST(self):  # noqa: N802
        path = urlparse(self.path).path
        try:
            body = self._body()
        except (ValueError, json.JSONDecodeError) as exc:
            return self._send(400, {"error": str(exc)})
        if path.startswith("/v1/skills/"):
            env = invoke(path.rsplit("/", 1)[1], body)
            code = 200 if env["ok"] else 404 if env["error"]["code"] == "unknown_skill" else 422
            return self._send(code, env)
        if path == "/v1/invoke":
            env = invoke(str(body.get("skill", "")), body.get("args") or {})
            return self._send(200 if env["ok"] else 422, env)
        if path == "/v1/plan":
            return self._send(200, run_plan(body, body.get("guardrails")))
        if path == "/v1/tool_calls":
            return self._send(200, tool_calls(body))
        if path == "/act":
            return self._send(200, act(body))
        self._send(404, {"error": f"no route {path}"})


def make_server(host: str = "127.0.0.1", port: int = 8300, quiet: bool = False) -> ThreadingHTTPServer:
    handler = type("SoloSkillsHandler", (Handler,), {"quiet": quiet})
    return ThreadingHTTPServer((host, port), handler)


def serve(host: str = "127.0.0.1", port: int = 8300) -> None:
    srv = make_server(host, port)
    print(f"solo skills {__version__}: {len(REGISTRY)} deterministic skills on http://{host}:{port}")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()

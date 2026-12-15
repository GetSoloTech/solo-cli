"""`solo ui`: open Solo App (the WebGPU web app) in the browser, connected to this machine.

The command starts a small HTTP bridge on 127.0.0.1 and opens Solo App with the bridge's port and a
one-time token in the URL fragment (fragments are never sent to a server). Solo App then reads this
machine's status and can send chat requests to a local engine through the bridge: the one named with
`--engine/--url`, else the solo-swarm node's OpenAI-compatible API on :8899, else a server an older
`solo serve` recorded in config.json.

The bridge only answers:
  - requests that carry the token (``Authorization: Bearer <token>``), and
  - browser requests whose Origin is Solo App (or a local dev server, or SOLO_UI_ALLOWED_ORIGINS).
It never returns the Solo Hub token.

Only typer and rich are imported at module level; the rest is standard library.
"""

from __future__ import annotations

import hmac
import json
import os
import platform
import secrets
import socket
import urllib.error
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Dict, Iterable, List, Optional
from urllib.parse import urlencode, urlsplit

import typer
from rich.console import Console

console = Console()

APP_URL_DEFAULT = "https://app.getsolo.tech"
DEFAULT_PORT = 41414
BRIDGE_VERSION = 1
DEV_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")
# The solo-swarm node's OpenAI-compatible API (`solo swarm join`).
NODE_URL = os.environ.get("SOLO_NODE_URL", "http://127.0.0.1:8899/v1")
# Largest request body the bridge forwards (chat requests with images can be large).
MAX_BODY = 32 * 1024 * 1024


# ---------------------------------------------------------------- pure helpers (tested)

def app_url() -> str:
    return (os.environ.get("SOLO_APP_URL") or APP_URL_DEFAULT).rstrip("/")


def origin_of(url: str) -> str:
    parts = urlsplit(url)
    return f"{parts.scheme}://{parts.netloc}"


def allowed_origins(base_url: Optional[str] = None) -> List[str]:
    extra = [o.strip().rstrip("/") for o in os.environ.get("SOLO_UI_ALLOWED_ORIGINS", "").split(",") if o.strip()]
    return [origin_of(base_url or app_url()), *DEV_ORIGINS, *extra]


def origin_ok(origin: Optional[str], allowed: Iterable[str]) -> bool:
    """Requests without an Origin (curl, scripts) pass; browser requests must come from an allowed origin."""
    return origin is None or origin.rstrip("/") in set(allowed)


def token_ok(header: Optional[str], token: str) -> bool:
    if not header or not header.startswith("Bearer "):
        return False
    return hmac.compare_digest(header[len("Bearer "):].strip(), token)


def connect_url(base_url: str, port: int, token: str, path: str = "/connect") -> str:
    """Solo App's connect page, with the bridge address in the fragment."""
    return f"{base_url.rstrip('/')}{path}#{urlencode({'port': port, 'token': token, 'v': BRIDGE_VERSION})}"


def cors_headers(origin: Optional[str]) -> Dict[str, str]:
    if not origin:
        return {}
    return {
        "Access-Control-Allow-Origin": origin,
        "Vary": "Origin",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Authorization, Content-Type",
        # Chrome's Private Network Access: a public https page may call this loopback server.
        "Access-Control-Allow-Private-Network": "true",
        "Access-Control-Max-Age": "600",
    }


def solo_dir() -> Path:
    return Path(os.environ.get("SOLO_HOME") or Path.home() / ".solo")


def load_config() -> dict:
    try:
        return json.loads((solo_dir() / "config.json").read_text())
    except (OSError, json.JSONDecodeError):
        return {}


def device_info(config: dict) -> dict:
    hw = config.get("hardware") or {}
    return {
        "hostname": socket.gethostname(),
        "os": hw.get("os") or platform.system(),
        "cpu": hw.get("cpu_model"),
        "memory_gb": hw.get("memory_gb"),
        "gpu_vendor": hw.get("gpu_vendor"),
        "gpu_model": hw.get("gpu_model"),
        "gpu_memory": hw.get("gpu_memory"),
    }


def hello_payload(config: dict, version: str) -> dict:
    return {"name": "solo-cli", "version": version, "bridge": BRIDGE_VERSION, "device": device_info(config)}


def logged_in() -> bool:
    return (solo_dir() / "token").exists()


def resolve_engine(config: dict, explicit: Optional[dict] = None, node_up: Optional[bool] = None) -> Optional[dict]:
    """The engine Solo App chats with: `--engine/--url`, else the swarm node if it answers, else a legacy server.

    `node_up` lets callers (and tests) pass in whether the node answered; by default it is probed.
    """
    from solo.commands import swarm

    if explicit and explicit.get("url"):
        return {"engine": explicit["engine"], "url": explicit["url"].rstrip("/"), "model": explicit.get("model") or ""}
    if node_up is None:
        node_up = _engine_get(NODE_URL + "/models", timeout=1.0) is not None
    if node_up:
        return {"engine": "solo-swarm", "url": NODE_URL, "model": ""}
    return swarm.active_engine(config)


def status_payload(config: dict, engine_reachable: Optional[bool], engine: Optional[dict] = None) -> dict:
    # Reuse `solo swarm`'s helpers so both commands agree on the node state.
    from solo.commands import swarm

    if engine is None:
        engine = swarm.active_engine(config)
    return {
        "hub": {"logged_in": logged_in()},
        "server": None if not engine else {**engine, "reachable": bool(engine_reachable)},
        "swarm": {"installed": swarm.find_binary() is not None, "running": swarm.running_pid() is not None},
    }


def cli_version() -> str:
    try:
        from importlib.metadata import version

        return version("solo-cli")
    except Exception:
        return "dev"


# ---------------------------------------------------------------- bridge server

def _engine_get(url: str, timeout: float = 2.0) -> Optional[bytes]:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.read()
    except (urllib.error.URLError, OSError, ValueError):
        return None


def make_handler(token: str, origins: List[str], explicit: Optional[dict] = None):
    class Handler(BaseHTTPRequestHandler):
        server_version = "solo-ui-bridge"

        def log_message(self, fmt, *args):  # keep the terminal quiet; tokens never reach the log
            pass

        # -- plumbing
        def _origin(self) -> Optional[str]:
            return self.headers.get("Origin")

        def _send(self, code: int, body: Optional[dict] = None, extra: Optional[Dict[str, str]] = None):
            data = b"" if body is None else json.dumps(body).encode()
            self.send_response(code)
            for k, v in {**cors_headers(self._origin() if origin_ok(self._origin(), origins) else None), **(extra or {})}.items():
                self.send_header(k, v)
            if body is not None:
                self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if data:
                self.wfile.write(data)

        def _guard(self) -> bool:
            if not origin_ok(self._origin(), origins):
                self._send(403, {"error": "origin not allowed"})
                return False
            if not token_ok(self.headers.get("Authorization"), token):
                self._send(401, {"error": "missing or wrong token"})
                return False
            return True

        # -- routes
        def do_OPTIONS(self):
            if not origin_ok(self._origin(), origins):
                self._send(403, {"error": "origin not allowed"})
                return
            self._send(204)

        def do_GET(self):
            if not self._guard():
                return
            config = load_config()
            if self.path == "/v1/hello":
                self._send(200, hello_payload(config, cli_version()))
            elif self.path == "/v1/status":
                engine = resolve_engine(config, explicit)
                reachable = None if not engine else _engine_get(engine["url"] + "/models") is not None
                self._send(200, status_payload(config, reachable, engine))
            elif self.path == "/v1/models":
                engine = resolve_engine(config, explicit)
                raw = _engine_get(engine["url"] + "/models") if engine else None
                if raw is None:
                    self._send(503, {"error": "no local engine; run `solo swarm join --engine <engine>`"})
                    return
                try:
                    self._send(200, json.loads(raw))
                except json.JSONDecodeError:
                    self._send(502, {"error": "local server returned invalid JSON"})
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            if not self._guard():
                return
            if self.path != "/v1/chat/completions":
                self._send(404, {"error": "not found"})
                return
            engine = resolve_engine(load_config(), explicit)
            if not engine:
                self._send(503, {"error": "no local engine; run `solo swarm join --engine <engine>`"})
                return
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                self._send(413 if length > MAX_BODY else 400, {"error": "bad request body"})
                return
            body = self.rfile.read(length)
            req = urllib.request.Request(engine["url"] + "/chat/completions", data=body, method="POST",
                                         headers={"Content-Type": "application/json"})
            try:
                upstream = urllib.request.urlopen(req, timeout=600)
            except urllib.error.HTTPError as e:
                self._send(e.code, {"error": f"local server error {e.code}"})
                return
            except (urllib.error.URLError, OSError):
                self._send(503, {"error": "local model server is not reachable"})
                return
            # Stream the response through unchanged (works for both SSE and plain JSON).
            with upstream:
                self.send_response(upstream.status)
                for k, v in cors_headers(self._origin()).items():
                    self.send_header(k, v)
                self.send_header("Content-Type", upstream.headers.get("Content-Type", "application/json"))
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                while True:
                    chunk = upstream.read1(64 * 1024) if hasattr(upstream, "read1") else upstream.read(64 * 1024)
                    if not chunk:
                        break
                    self.wfile.write(f"{len(chunk):X}\r\n".encode() + chunk + b"\r\n")
                    self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")

    return Handler


def start_bridge(port: int, token: str, origins: List[str], explicit: Optional[dict] = None) -> ThreadingHTTPServer:
    """Bind 127.0.0.1:port (or a free port if that one is taken)."""
    handler = make_handler(token, origins, explicit)
    try:
        return ThreadingHTTPServer(("127.0.0.1", port), handler)
    except OSError:
        return ThreadingHTTPServer(("127.0.0.1", 0), handler)


# ---------------------------------------------------------------- command

def ui(port: int = DEFAULT_PORT, open_browser: bool = True, path: str = "/connect",
       engine: Optional[str] = None, url: Optional[str] = None) -> None:
    from solo.commands import swarm

    try:
        explicit = swarm.explicit_engine(engine, url)
    except ValueError as e:
        console.print(f"[red]{e}[/red]")
        raise typer.Exit(2)
    if explicit and not explicit.get("url"):
        console.print("[red]--engine needs --url too, e.g. --url http://127.0.0.1:8000/v1[/red]")
        raise typer.Exit(2)
    token = secrets.token_urlsafe(24)
    base = app_url()
    server = start_bridge(port, token, allowed_origins(base), explicit)
    bound = server.server_address[1]
    url = connect_url(base, bound, token, path)

    console.print(f"[bold]Solo App[/bold] bridge on http://127.0.0.1:{bound}")
    if open_browser and webbrowser.open(url):
        console.print(f"Opened {base} in your browser.")
    else:
        console.print("Open this link in a WebGPU browser (Chrome or Edge):")
        console.print(url, soft_wrap=True)
    console.print("[dim]The link holds a one-time token. Press Ctrl+C to disconnect.[/dim]")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        console.print("Disconnected.")

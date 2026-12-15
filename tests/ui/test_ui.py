"""`solo ui`: the bridge's guards, payloads and proxy, against a stand-in model server."""

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest

from solo.commands import ui

APP = "https://app.getsolo.tech"
TOKEN = "t0k3n"


# ---------------------------------------------------------------- pure helpers

def test_connect_url_puts_secrets_in_fragment():
    url = ui.connect_url(APP, 41414, TOKEN)
    parts = urlsplit(url)
    assert parts.scheme == "https" and parts.netloc == "app.getsolo.tech" and parts.path == "/connect"
    assert parts.query == ""
    assert parse_qs(parts.fragment) == {"port": ["41414"], "token": [TOKEN], "v": [str(ui.BRIDGE_VERSION)]}


def test_app_url_default_and_override(monkeypatch):
    monkeypatch.delenv("SOLO_APP_URL", raising=False)
    assert ui.app_url() == "https://app.getsolo.tech"
    monkeypatch.setenv("SOLO_APP_URL", "http://localhost:3000/")
    assert ui.app_url() == "http://localhost:3000"


def test_origins(monkeypatch):
    monkeypatch.setenv("SOLO_UI_ALLOWED_ORIGINS", "https://preview.example.com/")
    allowed = ui.allowed_origins(APP + "/connect")
    assert allowed[0] == APP
    assert "http://localhost:3000" in allowed and "https://preview.example.com" in allowed
    assert ui.origin_ok(None, allowed)
    assert ui.origin_ok(APP, allowed)
    assert not ui.origin_ok("https://evil.example", allowed)
    assert not ui.origin_ok("https://studio.getsolo.tech", allowed)


def test_token_ok():
    assert ui.token_ok(f"Bearer {TOKEN}", TOKEN)
    assert not ui.token_ok("Bearer nope", TOKEN)
    assert not ui.token_ok(TOKEN, TOKEN)
    assert not ui.token_ok(None, TOKEN)


def test_status_payload_never_contains_hub_token(tmp_path, monkeypatch):
    monkeypatch.setenv("SOLO_HOME", str(tmp_path))
    (tmp_path / "token").write_text("secret-hub-token")
    config = {"active_model": {"server": "ollama", "name": "llama3.2", "port": 5070}}
    payload = ui.status_payload(config, engine_reachable=True)
    assert payload["hub"] == {"logged_in": True}
    assert payload["server"] == {"engine": "ollama", "url": "http://127.0.0.1:5070/v1", "model": "llama3.2", "reachable": True}
    assert "secret-hub-token" not in json.dumps(payload)


def test_resolve_engine_prefers_flags_then_node_then_legacy(tmp_path, monkeypatch):
    monkeypatch.setenv("SOLO_HOME", str(tmp_path))
    legacy = {"active_model": {"server": "ollama", "name": "llama3.2", "port": 5070}}
    explicit = {"engine": "vllm", "url": "http://127.0.0.1:8000/v1/", "model": ""}
    assert ui.resolve_engine(legacy, explicit, node_up=True)["url"] == "http://127.0.0.1:8000/v1"
    assert ui.resolve_engine(legacy, None, node_up=True) == {"engine": "solo-swarm", "url": ui.NODE_URL, "model": ""}
    assert ui.resolve_engine(legacy, None, node_up=False)["engine"] == "ollama"
    assert ui.resolve_engine({}, None, node_up=False) is None


def test_ui_rejects_engine_without_url_or_unknown_engine():
    import typer

    for kwargs in ({"engine": "vllm"}, {"engine": "nope", "url": "http://127.0.0.1:1/v1"}):
        with pytest.raises(typer.Exit) as exc:
            ui.ui(port=0, open_browser=False, **kwargs)
        assert exc.value.exit_code == 2


def test_status_payload_without_server(tmp_path, monkeypatch):
    monkeypatch.setenv("SOLO_HOME", str(tmp_path))
    payload = ui.status_payload({}, engine_reachable=None)
    assert payload["server"] is None and payload["hub"] == {"logged_in": False}


# ---------------------------------------------------------------- bridge, end to end

class FakeEngine(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path == "/v1/models":
            body = json.dumps({"object": "list", "data": [{"id": "llama3.2"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        body = ("data: " + json.dumps({"echo": req["messages"][-1]["content"]}) + "\n\ndata: [DONE]\n\n").encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def _serve(server):
    t = threading.Thread(target=server.serve_forever, daemon=True)
    t.start()
    return server


@pytest.fixture
def bridge(tmp_path, monkeypatch):
    engine = _serve(ThreadingHTTPServer(("127.0.0.1", 0), FakeEngine))
    monkeypatch.setenv("SOLO_HOME", str(tmp_path))
    (tmp_path / "config.json").write_text(json.dumps({
        "hardware": {"os": "Linux", "gpu_vendor": "NVIDIA"},
        "active_model": {"server": "vllm", "name": "llama3.2", "port": engine.server_address[1]},
    }))
    monkeypatch.setattr(ui, "NODE_URL", "http://127.0.0.1:9/v1")  # no swarm node here; use the recorded server
    server = _serve(ui.start_bridge(0, TOKEN, ui.allowed_origins(APP)))
    yield f"http://127.0.0.1:{server.server_address[1]}"
    server.shutdown()
    engine.shutdown()


def _call(url, method="GET", token=TOKEN, origin=APP, body=None):
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if origin:
        headers["Origin"] = origin
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def test_preflight_allows_solo_app_with_private_network(bridge):
    code, headers, _ = _call(bridge + "/v1/status", method="OPTIONS", token=None)
    assert code == 204
    assert headers["Access-Control-Allow-Origin"] == APP
    assert headers["Access-Control-Allow-Private-Network"] == "true"


def test_rejects_other_origins_and_bad_tokens(bridge):
    assert _call(bridge + "/v1/hello", origin="https://evil.example")[0] == 403
    assert _call(bridge + "/v1/hello", method="OPTIONS", token=None, origin="https://evil.example")[0] == 403
    assert _call(bridge + "/v1/hello", token=None)[0] == 401
    assert _call(bridge + "/v1/hello", token="wrong")[0] == 401


def test_hello_status_models(bridge):
    code, headers, body = _call(bridge + "/v1/hello")
    hello = json.loads(body)
    assert code == 200 and headers["Access-Control-Allow-Origin"] == APP
    assert hello["name"] == "solo-cli" and hello["bridge"] == ui.BRIDGE_VERSION and hello["device"]["gpu_vendor"] == "NVIDIA"

    status = json.loads(_call(bridge + "/v1/status")[2])
    assert status["server"]["engine"] == "vllm" and status["server"]["reachable"] is True

    models = json.loads(_call(bridge + "/v1/models")[2])
    assert models["data"][0]["id"] == "llama3.2"


def test_chat_is_proxied_and_streamed(bridge):
    code, headers, body = _call(bridge + "/v1/chat/completions", method="POST",
                                body={"model": "llama3.2", "stream": True, "messages": [{"role": "user", "content": "hi"}]})
    assert code == 200
    assert headers["Content-Type"] == "text/event-stream"
    assert b'{"echo": "hi"}' in body and b"[DONE]" in body


def test_unknown_route(bridge):
    assert _call(bridge + "/v1/nope")[0] == 404

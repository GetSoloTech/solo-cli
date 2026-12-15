"""`solo swarm`: command construction, and the join / leave flow against a stand-in binary.

Set SOLO_SWARM_REAL_BIN to a real solo-swarm binary to also run the end-to-end test.
"""

import json
import os
import stat
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from typer.testing import CliRunner

from solo.commands import swarm

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="solo-swarm has no Windows build yet")
runner = CliRunner()

FAKE = """#!/usr/bin/env python3
import json, os, sys, time
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write(json.dumps(sys.argv[1:]) + "\\n")
if sys.argv[1:2] == ["local"] and os.environ.get("FAKE_FAIL_LOCAL"):
    sys.stderr.write("vllm not reachable at http://127.0.0.1:5070/v1")
    sys.exit(1)
if sys.argv[1:2] == ["node"]:
    time.sleep(30)
if sys.argv[1:2] == ["wallet"]:
    print("balance 50000.0 wu")
"""


@pytest.fixture
def env(tmp_path, monkeypatch):
    home = tmp_path / "solo"
    home.mkdir()
    fake = tmp_path / "solo-swarm"
    fake.write_text(FAKE)
    fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
    log = tmp_path / "calls.jsonl"
    monkeypatch.setenv("SOLO_HOME", str(home))
    monkeypatch.setenv("SOLO_SWARM_BIN", str(fake))
    monkeypatch.setenv("FAKE_LOG", str(log))
    calls = lambda: [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    yield home, calls
    pid = swarm.running_pid()
    if pid:
        os.kill(pid, 15)


def serve_config(home, server="vllm", port=5070, name="Llama-3.2-1B-Instruct"):
    (home / "config.json").write_text(json.dumps({"active_model": {"server": server, "name": name, "port": port}}))


def test_active_engine_maps_solo_serve_servers():
    cfg = lambda server, port: {"active_model": {"server": server, "name": "m", "port": port}}
    assert swarm.active_engine(cfg("vllm", 5070)) == {"engine": "vllm", "url": "http://127.0.0.1:5070/v1", "model": "m"}
    assert swarm.active_engine(cfg("llama.cpp", 8081))["engine"] == "llamacpp"
    assert swarm.active_engine(cfg("ollama", 5070))["url"] == "http://127.0.0.1:5070/v1"
    assert swarm.active_engine({}) is None
    assert swarm.active_engine(cfg("something-else", 1)) is None
    # No port recorded: fall back to the server's saved default, then to 5070.
    assert swarm.active_engine({"active_model": {"server": "vllm"}, "server": {"vllm": {"default_port": 6000}}})["url"].endswith(":6000/v1")
    assert swarm.active_engine({"active_model": {"server": "vllm"}})["url"].endswith(":5070/v1")


def test_join_commands():
    engine = {"engine": "vllm", "url": "http://127.0.0.1:5070/v1", "model": "m"}
    cmds = swarm.join_commands("solo-swarm", engine, share=True, slots=8, bootstrap=["a:7470", "b:7470"])
    assert cmds == [
        ["solo-swarm", "init"],
        ["solo-swarm", "local", "add", "vllm", "--url", "http://127.0.0.1:5070/v1", "--slots", "8"],
        ["solo-swarm", "node", "--bootstrap", "a:7470,b:7470"],
    ]
    assert "--no-share" in swarm.join_commands("solo-swarm", engine, share=False)[1]
    # Nothing to share: still joins, on grace credit.
    assert swarm.join_commands("solo-swarm", None) == [["solo-swarm", "init"], ["solo-swarm", "node"]]
    # No engine known: let solo-swarm find running ones; never when the user opted out of sharing.
    assert swarm.join_commands("solo-swarm", None, detect=True)[1] == ["solo-swarm", "local", "detect", "--add"]
    assert swarm.join_commands("solo-swarm", None, share=False, detect=True) == [["solo-swarm", "init"], ["solo-swarm", "node"]]
    # A named engine on its default port, with a model.
    named = swarm.explicit_engine("llama.cpp", None, "qwen3-8b")
    assert swarm.join_commands("solo-swarm", named)[1] == ["solo-swarm", "local", "add", "llamacpp", "--model", "qwen3-8b", "--slots", "4"]


def test_explicit_engine_names_match_solo_swarm():
    for given, expected in [("vllm", "vllm"), ("Ollama", "ollama"), ("llama.cpp", "llamacpp"), ("sglang", "sglang"),
                            ("lmstudio", "lmstudio"), ("magnitude", "magnitude")]:
        assert swarm.explicit_engine(given, None)["engine"] == expected
    assert swarm.explicit_engine(None, "http://x") is None
    with pytest.raises(ValueError, match="unknown engine"):
        swarm.explicit_engine("tgi", None)


def test_join_without_solo_serve_detects_or_uses_the_named_engine(env):
    home, calls = env
    out = runner.invoke(swarm.app, ["join", "--dry-run"])
    assert out.exit_code == 0 and "local detect --add" in out.output and "solo serve" not in out.output
    named = runner.invoke(swarm.app, ["join", "--dry-run", "--engine", "vllm", "--url", "http://127.0.0.1:8000/v1"])
    assert "local add vllm --url http://127.0.0.1:8000/v1 --slots 4" in named.output
    # A named engine wins over a server an older `solo serve` recorded.
    serve_config(home, "ollama", 5070)
    assert "local add vllm" in runner.invoke(swarm.app, ["join", "--dry-run", "-e", "vllm"]).output
    bad = runner.invoke(swarm.app, ["join", "--dry-run", "--engine", "tgi"])
    assert bad.exit_code == 2 and "unknown engine" in bad.output
    assert calls() == []


def test_join_dry_run_prints_the_plan(env):
    home, calls = env
    serve_config(home, "ollama", 5070)
    out = runner.invoke(swarm.app, ["join", "--dry-run", "-b", "seed:7470"])
    assert out.exit_code == 0, out.output
    assert "local add ollama --url http://127.0.0.1:5070/v1 --slots 4" in out.output
    assert out.output.strip().splitlines()[-1].endswith("node --bootstrap seed:7470")
    assert calls() == [], "a dry run must not run anything"


def test_join_registers_the_served_model_then_leave_stops_the_node(env):
    home, calls = env
    serve_config(home, "vllm", 5070)
    out = runner.invoke(swarm.app, ["join", "--bootstrap", "seed:7470"])
    assert out.exit_code == 0, out.output
    assert calls()[:2] == [["init"], ["local", "add", "vllm", "--url", "http://127.0.0.1:5070/v1", "--slots", "4"]]
    assert ["node", "--bootstrap", "seed:7470"] in calls() or _wait(lambda: ["node", "--bootstrap", "seed:7470"] in calls())
    pid = swarm.running_pid()
    assert pid, "the node keeps running in the background"
    again = runner.invoke(swarm.app, ["join"])
    assert again.exit_code == 1 and "already running" in again.output
    assert runner.invoke(swarm.app, ["leave"]).exit_code == 0
    assert _wait(lambda: swarm.running_pid() is None)


def test_join_explains_an_engine_that_is_not_running(env, monkeypatch):
    home, _ = env
    serve_config(home)
    monkeypatch.setenv("FAKE_FAIL_LOCAL", "1")
    out = runner.invoke(swarm.app, ["join"])
    assert out.exit_code == 1
    text = " ".join(out.output.split())  # rich wraps long lines
    assert "not reachable" in text and "solo-swarm local launch" in text and "--engine vllm" in text
    assert swarm.running_pid() is None


def test_passthrough_and_missing_binary(env, monkeypatch):
    _, calls = env
    assert runner.invoke(swarm.app, ["wallet", "--url", "http://127.0.0.1:9"]).exit_code == 0
    runner.invoke(swarm.app, ["privacy", "set", "strict"])
    runner.invoke(swarm.app, ["privacy"])
    runner.invoke(swarm.app, ["connect", "claude-code", "--print"])
    assert calls() == [["wallet", "--url", "http://127.0.0.1:9"], ["privacy", "set", "strict"], ["privacy", "status"],
                       ["connect", "claude-code", "--print"]]
    monkeypatch.setenv("SOLO_SWARM_BIN", "/nonexistent/solo-swarm")
    out = runner.invoke(swarm.app, ["wallet"])
    assert out.exit_code == 1 and "solo swarm install" in out.output


def _wait(cond, seconds=5.0):
    end = time.time() + seconds
    while time.time() < end:
        if cond():
            return True
        time.sleep(0.05)
    return False


# ---------------------------------------------------------------- end to end, real binary

class _Engine(BaseHTTPRequestHandler):
    """A stand-in for a local OpenAI-compatible engine (vLLM, Ollama, llama.cpp, ...)."""

    def log_message(self, *a):
        pass

    def do_GET(self):
        body = json.dumps({"object": "list", "data": [{"id": "llama3.2-1b", "object": "model"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Connection", "close")
        self.end_headers()
        for word in ["served", "by", "a", "local", "engine"]:
            chunk = {"choices": [{"index": 0, "delta": {"content": word + " "}, "finish_reason": None}]}
            self.wfile.write(f"data: {json.dumps(chunk)}\n\n".encode())
        self.wfile.write(b'data: {"choices":[{"index":0,"delta":{},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n')


@pytest.mark.skipif(not os.environ.get("SOLO_SWARM_REAL_BIN"), reason="set SOLO_SWARM_REAL_BIN to a solo-swarm binary")
def test_end_to_end_with_the_real_binary(tmp_path, monkeypatch):
    import subprocess
    import urllib.request

    engine = ThreadingHTTPServer(("127.0.0.1", 0), _Engine)
    threading.Thread(target=engine.serve_forever, daemon=True).start()
    home = tmp_path / "solo"
    home.mkdir()
    monkeypatch.setenv("SOLO_HOME", str(home))
    monkeypatch.setenv("SOLO_SWARM_HOME", str(tmp_path / "swarm"))
    monkeypatch.setenv("SOLO_SWARM_BIN", os.environ["SOLO_SWARM_REAL_BIN"])
    url = f"http://127.0.0.1:{engine.server_address[1]}/v1"
    out = runner.invoke(swarm.app, ["join", "--http", "127.0.0.1:18899", "--engine", "vllm", "--url", url, "--model", "llama3.2-1b"])
    try:
        assert out.exit_code == 0, out.output
        assert _wait(lambda: _up("http://127.0.0.1:18899/health"), 10)
        req = urllib.request.Request(
            "http://127.0.0.1:18899/api/v1/chat/completions",
            json.dumps({"model": "vllm/llama3.2-1b", "messages": [{"role": "user", "content": "hi"}]}).encode(),
            {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=10) as r:
            answer = json.load(r)
        assert answer["choices"][0]["message"]["content"].strip() == "served by a local engine"
        wallet = subprocess.run([os.environ["SOLO_SWARM_REAL_BIN"], "wallet", "--url", "http://127.0.0.1:18899"],
                                capture_output=True, text=True)
        assert "vllm/llama3.2-1b" in wallet.stdout
    finally:
        runner.invoke(swarm.app, ["leave"])
        engine.shutdown()


def _up(url):
    import urllib.request
    try:
        return urllib.request.urlopen(url, timeout=1).status == 200
    except OSError:
        return False

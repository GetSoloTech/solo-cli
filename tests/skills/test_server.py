"""HTTP API, the solo-router /act contract, and OpenAI tool-call execution."""

import json
import threading
import urllib.error
import urllib.request

import pytest

from solo.skills.server import make_server

OBJECTS = {"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.18, -0.08, 0.0]}
PLAN = "move_above(red_cube)\ngrasp(red_cube)\nlift()\nmove_above(bowl)\nrelease(bowl)\ngo_home()"


@pytest.fixture(scope="module")
def base():
    srv = make_server("127.0.0.1", 0, quiet=True)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


def call(base, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(base + path, data=data, headers={"content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read()), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read()), dict(e.headers)


def test_health_and_listing(base):
    code, body, _ = call(base, "/health")
    assert code == 200 and body["skills"] >= 30
    _, tools, _ = call(base, "/v1/tools?category=so101")
    assert {t["function"]["name"] for t in tools["tools"]} >= {"move_above", "grasp", "so101_execute_plan"}


def test_invoke_has_digest_header(base):
    code, env, headers = call(base, "/v1/skills/euler_to_quat", {"roll": 0, "pitch": 0, "yaw": 0})
    assert code == 200 and env["ok"] and headers["x-solo-skills-digest"] == env["digest"]
    code, env, _ = call(base, "/v1/skills/euler_to_quat", {"roll": "x", "pitch": 0, "yaw": 0})
    assert code == 422 and env["error"]["code"] == "invalid_args"


def test_act_runs_plan_and_honours_guardrails(base):
    body = {"instruction": PLAN, "observation": {"objects": OBJECTS}, "guardrails": {"max_speed_mps": 0.05}}
    _, slow, _ = call(base, "/act", body)
    _, fast, _ = call(base, "/act", {**body, "guardrails": {}})
    assert slow["type"] == "joint_trajectory" and slow["solo_skills"]["completed"]
    assert slow["points"][-1]["t"] > 2.5 * fast["points"][-1]["t"]
    # Same request, same digest.
    assert call(base, "/act", body)[1]["solo_skills"]["digest"] == slow["solo_skills"]["digest"]


def test_act_stop_and_hold(base):
    _, stop, _ = call(base, "/act", {"instruction": "STOP!"})
    assert stop["type"] == "stop" and stop["hold_position"]
    _, hold, _ = call(base, "/act", {"instruction": "do a backflip"})
    assert hold["type"] == "hold"
    _, hold, _ = call(base, "/act", {"instruction": "x", "observation": {"skill": "so101_inverse_kinematics",
                                                                           "args": {"tip": [1, 0, 0]}}})
    assert hold["type"] == "hold" and hold["solo_skills"]["error"]["code"] == "unreachable"


def test_tool_calls(base):
    calls = [{"id": "a", "type": "function", "function": {"name": "euler_to_quat",
                                                          "arguments": '{"roll":0,"pitch":0,"yaw":0}'}},
             {"id": "b", "type": "function", "function": {"name": "nope", "arguments": "{}"}}]
    _, out, _ = call(base, "/v1/tool_calls", {"tool_calls": calls})
    a, b = out["messages"]
    assert a["role"] == "tool" and a["tool_call_id"] == "a" and json.loads(a["content"])["ok"]
    assert json.loads(b["content"])["error"]["code"] == "unknown_skill"


def test_plan_endpoint_runs_generic_calls(base):
    _, out, _ = call(base, "/v1/plan", {"plan": 'euler_to_quat(roll=0, pitch=0, yaw=0)\nemergency_stop()'})
    assert out["ok"] and out["action"]["type"] == "stop"

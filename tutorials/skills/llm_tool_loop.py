"""LLM function calling with Solo skills as the tools, through solo-router's OpenAI-compatible endpoint.

    solo skills serve                      # :8300
    solo-router serve --proxy              # :8899, with e.g. ANTHROPIC_API_KEY set
    python examples/llm_tool_loop.py "put the red cube in the bowl"

The model plans; every number the robot acts on comes from a deterministic skill.
`robot.overrides` pins the route to a planner. solo-router v0.1 forwards `tools` to OpenAI-format
providers (OpenAI, Nebius); with a model that answers in text instead, the skill calls in its reply
are parsed and run through /v1/plan, so both paths end in the same deterministic executor.
Standard library only.
"""

import json
import sys
import urllib.request

ROUTER = "http://127.0.0.1:8899/v1/chat/completions"
SKILLS = "http://127.0.0.1:8300"
OBJECTS = {"red_cube": [0.2, 0.05, 0.0125], "blue_cube": [0.24, -0.02, 0.0125], "bowl": [0.18, -0.08, 0.0]}


def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return json.loads(r.read())


def main(task):
    tools = get(SKILLS + "/v1/tools?category=so101")["tools"]
    messages = [
        {"role": "system", "content": "You control an SO-101 arm. Call so101_execute_plan with the objects you are "
                                      "given and a plan of skill calls (move_above(obj), grasp(obj), lift(), "
                                      "release(obj), go_home()), or reply with only those calls, one per line. "
                                      "Never invent object positions."},
        {"role": "user", "content": f"Objects (m, base frame): {json.dumps(OBJECTS)}\nTask: {task}"},
    ]
    for _ in range(4):
        reply = post(ROUTER, {"model": "solo/auto", "messages": messages, "tools": tools,
                              "robot": {"embodiment": "so101", "overrides": {"intent": "planning"}}})
        msg = reply["choices"][0]["message"]
        messages.append(msg)
        if not msg.get("tool_calls"):
            out = post(SKILLS + "/v1/plan", {"plan": msg.get("content") or "", "objects": OBJECTS})
            print(msg.get("content"))
            print(f"plan executed: ok={out['ok']} action={out['action']['type']}")
            return
        results = post(SKILLS + "/v1/tool_calls", {"tool_calls": msg["tool_calls"]})["messages"]
        for m in results:
            env = json.loads(m["content"])
            print(f"{m['name']}: ok={env['ok']} digest={env['digest'][:12]}")
        messages.extend(results)


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "put the red cube in the bowl")

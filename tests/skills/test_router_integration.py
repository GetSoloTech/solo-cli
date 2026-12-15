"""solo-router routes skill calls to solo-skills and forwards /v1/actions to its /act.

Skipped unless solo-router is installed (pip install git+https://github.com/ddiddi/solo-router).
"""

import json
import pathlib
import threading
import urllib.request

import pytest

yaml = pytest.importorskip("yaml")
solo_router = pytest.importorskip("solo_router")

from solo.skills.router_config import merge_router_config, overlay_text  # noqa: E402
from solo.skills.server import make_server  # noqa: E402


@pytest.fixture(scope="module")
def fleet(tmp_path_factory):
    srv = make_server("127.0.0.1", 0, quiet=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = yaml.safe_load((pathlib.Path(solo_router.__file__).parent / "router.yaml").read_text())
    merged = merge_router_config(base, yaml.safe_load(overlay_text()),
                                 f"http://127.0.0.1:{srv.server_address[1]}")
    path = tmp_path_factory.mktemp("cfg") / "fleet.yaml"
    path.write_text(yaml.safe_dump(merged, sort_keys=False))
    yield path
    srv.shutdown()
    srv.server_close()


def _router(path):
    from solo_router.config import load_config
    from solo_router.router import Router

    return Router(load_config(str(path)))


def _route(router, **req):
    from solo_router.signals import RobotRequest

    return router.route(RobotRequest.from_dict(req))


PLAN = "move_above(red_cube)\ngrasp(red_cube)\nlift()\nmove_above(bowl)\nrelease(bowl)\ngo_home()"


def test_routing(fleet):
    r = _router(fleet)
    assert _route(r, instruction=PLAN, embodiment="so101").model == "solo-skills"
    assert _route(r, instruction='astar_grid({"grid": ["..."]})').model == "solo-skills"
    assert _route(r, instruction="grasp it", overrides={"intent": "skill"}).model == "solo-skills"
    # Natural language still goes to learned policies, and stop still wins.
    assert _route(r, instruction="pick up the red cup", embodiment="so101", observations=["rgb"]).model != "solo-skills"
    assert _route(r, instruction="stop!").model == "safety-controller"


def test_actions_forwarded_to_act(fleet):
    from solo_router.server import App

    app = App(_router(fleet), dry_run=False)
    body = {"instruction": PLAN, "embodiment": "so101",
            "observation": {"objects": {"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.18, -0.08, 0.0]}}}
    code, out, headers = app.actions(body, {})
    assert code == 200 and out["route"]["model"] == "solo-skills"
    assert out["action"]["type"] == "joint_trajectory" and out["action"]["solo_skills"]["completed"]
    assert json.dumps(out["action"]["solo_skills"]["objects"]["red_cube"]) == "[0.18, -0.08, 0.0185]"

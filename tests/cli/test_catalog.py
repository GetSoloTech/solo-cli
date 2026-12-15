"""Hub catalog: the Hub when it answers, the bundled copy when it doesn't, and `solo robots` on top."""

import json

import pytest
import requests


class FakeResponse:
    def __init__(self, status=200, body=None, content_type="application/json"):
        self.status_code, self._body, self.headers = status, body, {"content-type": content_type}
        self.content = json.dumps(body).encode() if body is not None else b""

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))


HUB_ROBOTS = [{"slug": "so101", "name": "SO-101 (Hub)", "kind": "arm", "cli_types": ["so101"], "policies": ["act"],
               "skills": ["so101-pick-and-place"], "summary": "from the hub"}]


def hub(monkeypatch, routes):
    calls = []

    def get(url, **kw):
        calls.append(url)
        for suffix, resp in routes.items():
            if url.endswith(suffix):
                return resp
        return FakeResponse(404, {})

    monkeypatch.setattr(requests, "get", get)
    return calls


def test_offline_falls_back_to_the_bundled_catalog():
    from solo.hub.catalog import fetch

    for kind in ("robots", "skills", "workshops"):
        items, source = fetch(kind)
        assert source == "bundled" and items, kind


@pytest.mark.parametrize("bad", [FakeResponse(404, {}), FakeResponse(200, "<html>", "text/html"),
                                 FakeResponse(200, {"data": []}), FakeResponse(500, {"error": "x"})])
def test_a_hub_without_the_endpoint_is_ignored(monkeypatch, bad):
    from solo.hub.catalog import fetch

    hub(monkeypatch, {"/api/v1/robots": bad})
    items, source = fetch("robots")
    assert source == "bundled" and items[0]["slug"] == "so101"


def test_the_hub_wins_when_it_answers(monkeypatch):
    from solo.hub.catalog import fetch

    calls = hub(monkeypatch, {"/api/v1/robots": FakeResponse(200, {"data": HUB_ROBOTS})})
    assert fetch("robots") == (HUB_ROBOTS, "hub")
    assert calls == ["https://hub.getsolo.tech/api/v1/robots"]
    assert fetch("robots", offline=True)[1] == "bundled" and len(calls) == 1


@pytest.mark.parametrize("name,slug", [("so101", "so101"), ("SO100", "so101"), ("bi_so101", "so101"), ("bi_yam", "yam"),
                                       ("yam", "yam"), ("Koch v1.1", "koch"), ("realman_r1d2", "realman-r1d2")])
def test_find_robot_accepts_slugs_robo_types_and_names(name, slug):
    from solo.hub.catalog import find_robot

    assert find_robot(name)["slug"] == slug


def test_every_robo_type_belongs_to_exactly_one_robot():
    from solo.commands.robots.lerobot.utils.helper import ROBOT_TYPE_MENU
    from solo.hub.catalog import ROBOTS

    owners = {t: r["slug"] for r in ROBOTS for t in r["cli_types"]}
    assert sum(len(r["cli_types"]) for r in ROBOTS) == len(owners)  # no type claimed twice
    assert {rtype for _, rtype in ROBOT_TYPE_MENU.values()} == set(owners)


def test_robot_policies_are_ones_robo_train_offers():
    import re
    from pathlib import Path

    from solo.hub.catalog import ROBOTS

    training = Path(__file__).resolve().parents[2] / "solo/commands/robots/lerobot/modes/training.py"
    offered = set(re.findall(r'"\d+": "(\w+)"', training.read_text(encoding="utf-8")))
    assert {"act", "smolvla", "pi05", "groot"} <= offered
    for robot in ROBOTS:
        assert set(robot["policies"]) <= offered, robot["slug"]


def test_robots_list_and_show(cli):
    out = cli("robots", "list").output
    assert "Robots (bundled)" in out and "bi_yam" in out and "Hub only" in out
    shown = cli("robots", "show", "bi_yam")
    assert shown.exit_code == 0
    assert 'pip install "solo-cli[yam]"' in shown.output  # brackets survive Rich markup
    assert "pi05, groot" in shown.output and "yam-bimanual-vla" in shown.output
    assert "solo workshops run yam-bimanual-vla" in shown.output


def test_robots_show_uses_hub_skill_packs(monkeypatch, cli):
    hub(monkeypatch, {"/api/v1/robots": FakeResponse(200, {"data": HUB_ROBOTS})})
    out = cli("robots", "show", "so101").output
    assert "SO-101 (Hub)" in out and "Skill packs: so101-pick-and-place" in out


def test_unknown_robot_lists_the_known_ones(cli):
    result = cli("robots", "show", "[bold]r2d2")
    assert result.exit_code == 1 and "[bold]r2d2" in result.output and "so101" in result.output


def test_models_list_renders_hub_rows(cli, monkeypatch):
    from solo.hub.client import SoloHubClient

    seen = {}

    def list_models(self, **kw):
        seen.update(kw)
        return {"items": [{"name": "so101-act", "updatedAt": "2026-12-01T10:00:00Z", "organization": {"name": "acme"},
                           "tags": [{"name": "act"}, {"name": "so101"}]}], "totalCount": 30, "limit": 25}

    monkeypatch.setattr(SoloHubClient, "__init__", lambda self, *a, **k: None)
    monkeypatch.setattr(SoloHubClient, "list_models", list_models)
    result = cli("models", "list", "-q", "act", "-v", "private")
    assert result.exit_code == 0
    assert seen == {"page": 1, "limit": 25, "model_type": "PRIVATE", "search": "act"}
    assert "acme/so101-act" in result.output and "act, so101" in result.output and "2026-12-01" in result.output
    assert "--page 2" in result.output


def test_models_list_rejects_unknown_visibility(cli):
    assert cli("models", "list", "-v", "everyone").exit_code == 2


def test_models_finetune_group_is_wired(cli):
    out = cli("models", "finetune", "--help").output
    for sub in ("gen", "status", "download", "run"):
        assert f" {sub} " in out

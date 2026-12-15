"""The CLI's shape: robot ops + Solo Hub assets up front, serving moved to solo-router."""

import pytest

GROUPS = ["robo", "setup", "login", "logout", "whoami", "robots", "models", "skills", "workshops", "swarm"]
MOVED = ["serve", "stop", "test", "list", "benchmark"]


def test_help_shows_robot_and_hub_commands_only(cli):
    out = cli("--help").output
    for name in GROUPS:
        assert f" {name} " in out, name
    for name in [*MOVED, "status", "download", "setup-usb"]:
        assert f"│ {name} " not in out, f"{name} should be hidden"
    assert "solo-router" in out


@pytest.mark.parametrize("command", MOVED + ["status"])
def test_moved_commands_explain_where_they_went_and_fail(cli, command):
    result = cli(command)
    assert result.exit_code == 2  # scripts that relied on them fail loudly
    assert "moved to solo-router" in result.output
    assert "pip install solo-router" in result.output


def test_serve_translates_old_flags_to_solo_swarm(cli):
    result = cli("serve", "--server", "llama.cpp", "--model", "bartowski/Qwen3-8B-GGUF", "--port", "5070", "--ui")
    assert result.exit_code == 2
    assert "solo-swarm local launch llamacpp --model bartowski/Qwen3-8B-GGUF" in result.output
    assert "solo swarm join --engine llamacpp" in result.output


@pytest.mark.parametrize("server,engine", [("ollama", "ollama"), ("vllm", "vllm"), ("llama.cpp", "llamacpp"), (None, "vllm")])
def test_engine_names_match_solo_swarm(server, engine):
    from solo.commands.moved import replacement
    from solo.commands.swarm import ENGINES

    lines = replacement("serve", engine=server)
    assert lines[0].startswith(f"solo-swarm local launch {engine} ")
    assert lines[1].startswith(f"solo swarm join --engine {engine} ")
    assert engine in ENGINES.values()  # `solo swarm join --engine` accepts it


def test_stub_hints_only_name_real_solo_swarm_subcommands():
    """Every `solo swarm X` a stub suggests exists in the swarm sub-app."""
    import typer

    from solo.commands.moved import MOVED, replacement
    from solo.commands.swarm import app as swarm_app

    names = set(typer.main.get_command(swarm_app).commands)
    for command in MOVED:
        for line in replacement(command):
            if line.startswith("solo swarm "):
                assert line.split()[2] in names, line


def test_status_with_a_model_still_checks_training_on_the_hub(cli, monkeypatch):
    seen = []
    monkeypatch.setattr("solo.commands.model_status.model_status", seen.append)
    assert cli("status", "acme/so101-act").exit_code == 0
    assert seen == ["acme/so101-act"]


def test_old_aliases_still_work(cli, monkeypatch):
    calls = []
    monkeypatch.setattr("solo.commands.download.download", lambda m, local_dir=None: calls.append(("dl", m, local_dir)))
    monkeypatch.setattr("solo.commands.setup_usb.setup_usb", lambda auto_confirm=False: calls.append(("usb", auto_confirm)))
    assert cli("download", "acme/act", "-d", "out").exit_code == 0
    assert cli("setup-usb", "-y").exit_code == 0
    assert cli("robo", "--setup-usb", "--yes").exit_code == 0
    assert cli("models", "download", "solo:acme/act").exit_code == 0
    assert calls == [("dl", "acme/act", "out"), ("usb", True), ("usb", True), ("dl", "solo:acme/act", None)]


def test_no_serving_code_left():
    import importlib.util

    for module in ["solo.commands.serve", "solo.commands.stop", "solo.commands.benchmark",
                   "solo.utils.server_utils", "solo.utils.llama_cpp_utils", "solo.utils.docker_utils"]:
        assert importlib.util.find_spec(module) is None, module
    from solo.config.config_loader import load_config

    assert "servers" not in load_config()


def test_setup_saves_robot_and_drops_the_server_choice(cli, monkeypatch, tmp_path):
    import json

    import solo.main as main

    cfg = tmp_path / "config.json"
    cfg.write_text(json.dumps({"server": {"type": "ollama"}, "lerobot": {"leader_port": "/dev/ttyACM0"}}))
    monkeypatch.setattr(main, "CONFIG_PATH", str(cfg))
    monkeypatch.setattr(main, "hardware_info", lambda t: ("cpu", 8, 32.0, "None", "None", 0, "CPU", "Linux"))
    answers = {"robot type": "7", "username": "me"}  # 7 = bimanual YAM in the robot menu
    monkeypatch.setattr(main.Prompt, "ask", lambda q, **k: next(v for key, v in answers.items() if key in q.lower()))
    monkeypatch.setattr(main.Confirm, "ask", lambda *a, **k: False)
    monkeypatch.setattr(main.typer, "prompt", lambda *a, **k: "hf_token")
    result = cli("setup")
    assert result.exit_code == 0, result.output
    saved = json.loads(cfg.read_text(encoding="utf-8"))
    assert saved["lerobot"] == {"leader_port": "/dev/ttyACM0", "robot_type": "bi_yam"}
    assert "server" not in saved and saved["hardware"]["use_gpu"] is False
    assert "solo workshops list --robot bi_yam" in result.output

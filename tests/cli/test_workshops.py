"""Workshop modules: valid manifests, scripts that only use real solo commands, and a runner that works."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import typer

REPO = Path(__file__).resolve().parents[2]
ROOT = REPO / "solo" / "workshops"
MODULES = sorted(p.name for p in ROOT.iterdir() if (p / "workshop.json").is_file())


def manifest(module):
    return json.loads((ROOT / module / "workshop.json").read_text(encoding="utf-8"))


def solo_commands(module, tmp_path):
    """Run each shell script under bash with a `solo` stub that records its argv, so quoting and line
    continuations are parsed by bash itself. `sudo`, `ip` and `pip` are stubbed too; `solo whoami` fails so
    `solo whoami || solo login` exercises both sides."""
    if os.name == "nt" or not shutil.which("bash"):
        pytest.skip("needs bash")
    bindir, log = tmp_path / "stubs", tmp_path / "argv.jsonl"
    bindir.mkdir(exist_ok=True)
    (bindir / "solo").write_text(
        f"#!{sys.executable}\nimport json, sys\nopen({str(log)!r}, 'a').write(json.dumps(sys.argv[1:]) + '\\n')\n"
        "sys.exit(1 if sys.argv[1:2] == ['whoami'] else 0)\n")
    for tool in ("sudo", "ip", "pip"):
        (bindir / tool).write_text("#!/bin/sh\nexit 0\n")
    for stub in bindir.iterdir():
        stub.chmod(0o755)
    env = {**os.environ, "PATH": f"{bindir}{os.pathsep}{os.environ['PATH']}", "DATASET": "me/cube-in-bowl"}
    out = []
    for script in sorted((ROOT / module / "scripts").glob("*.sh")):
        log.write_text("")
        subprocess.run(["bash", str(script)], check=True, env=env, cwd=tmp_path, timeout=30)
        out += [(script.name, json.loads(line)) for line in log.read_text(encoding="utf-8").splitlines()]
    return out


def test_there_are_workshops_for_beginners_to_advanced():
    levels = {manifest(m)["level"] for m in MODULES}
    assert {"beginner", "intermediate", "advanced"} <= levels and len(MODULES) >= 4


def test_index_json_is_generated_from_the_manifests():
    from solo.commands.workshops import build_index

    assert (ROOT / "index.json").read_text(encoding="utf-8") == build_index(ROOT), "run `solo workshops index`"


@pytest.mark.parametrize("module", MODULES)
def test_manifest_is_complete_and_consistent(module):
    from solo.hub.catalog import ROBOTS

    m = manifest(module)
    assert m["id"] == module
    assert m["level"] in {"beginner", "intermediate", "advanced"} and m["duration_min"] > 0
    assert m["title"] and m["summary"] and m["prerequisites"] and m["steps"]
    robots = {r["slug"]: r for r in ROBOTS}
    for slug in m["robots"]:
        assert slug in robots, slug
        assert set(m["models"]) <= set(robots[slug]["policies"]), "workshop trains a policy its robot doesn't offer"
    for pack in m["skills"]:
        assert (REPO / "skills" / pack / "SKILL.md").is_file(), pack
    seen_scripts = set()
    for n, step in enumerate(m["steps"], 1):
        script = ROOT / module / step["script"]
        assert script.is_file() and step["title"] and step["instructions"]
        assert script.name.startswith(f"{n:02d}_"), "scripts are numbered in step order"
        seen_scripts.add(script.name)
    assert seen_scripts == {p.name for p in (ROOT / module / "scripts").iterdir()}, "every script belongs to a step"
    readme = (ROOT / module / "README.md").read_text(encoding="utf-8")
    assert readme.startswith(f"# {m['title']}") and all(s["title"] in readme for s in m["steps"])


@pytest.mark.parametrize("module", MODULES)
def test_scripts_are_valid_and_executable(module):
    for script in sorted((ROOT / module / "scripts").iterdir()):
        text = script.read_text(encoding="utf-8")
        assert "\r\n" not in text, f"{script.name}: CRLF breaks bash"
        if os.name != "nt":
            assert os.access(script, os.X_OK), f"{script.name} is not executable"
        if script.suffix == ".sh":
            assert text.startswith("#!/usr/bin/env bash\n") and "set -euo pipefail" in text
            if shutil.which("bash") and os.name != "nt":
                subprocess.run(["bash", "-n", str(script)], check=True)
        else:
            compile(text, str(script), "exec")


@pytest.mark.parametrize("module", MODULES)
def test_scripts_only_call_real_visible_solo_commands(module, tmp_path):
    """Resolve each `solo ...` line through the real Click tree and parse its options, without running it."""
    from solo.cli import app

    root = typer.main.get_command(app)
    commands = solo_commands(module, tmp_path)
    assert commands, f"{module} never calls solo"
    for script, argv in commands:
        cmd, args, path = root, list(argv), []
        # Typer >= 0.20 vendors Click, so walk groups by their API rather than isinstance(click.Group).
        while hasattr(cmd, "commands") and args:
            name, *args = args
            sub = cmd.commands.get(name)
            assert sub is not None, f"{script}: unknown command `solo {' '.join(argv)}`"
            assert not sub.hidden, f"{script}: uses the hidden/legacy command `solo {name}`"
            cmd, path = sub, path + [name]
        assert not hasattr(cmd, "commands"), f"{script}: `solo {' '.join(argv)}` stops at a group"
        cmd.make_context(" ".join(["solo", *path]), args)  # raises on an unknown option or a missing argument


def test_list_show_and_filter(cli):
    out = cli("workshops", "list").output
    assert "Solo workshops (bundled)" in out and all(m in out for m in MODULES)
    assert "intermediate · ~180 min · so101 · smolvla, act" in out
    yam = cli("workshops", "list", "--robot", "bi_yam").output  # a `solo robo` type maps to its Hub slug
    assert "yam-bimanual-vla" in yam and "so101-first-arm" not in yam
    shown = cli("workshops", "show", "so101-first-arm").output
    assert "Your first robot arm" in shown and "Calibrate both arms" in shown


def test_unknown_workshop(cli):
    result = cli("workshops", "show", "nope")
    assert result.exit_code == 1 and "Available:" in result.output


def test_dry_run_walks_every_step_without_running(cli, monkeypatch):
    monkeypatch.setattr(subprocess, "call", lambda *a, **k: pytest.fail("dry run must not execute"))
    out = cli("workshops", "run", "yam-bimanual-vla", "--dry-run").output
    m = manifest("yam-bimanual-vla")
    for n, step in enumerate(m["steps"], 1):
        assert f"Step {n}/{len(m['steps'])}: {step['title']}" in out
    assert 'pip install "solo-cli[yam]"' in out and "set -euo" not in out and "#!/usr/bin" not in out


def test_preview_hides_docstrings_and_comments():
    from solo.commands.workshops import preview_lines

    body = '#!/usr/bin/env python3\n"""Doc\nmore doc\n"""\nimport json\n# note\n\nx = 1\n'
    assert preview_lines(body) == ["import json", "x = 1"]
    assert preview_lines('"""One line."""\nprint(1)\n') == ["print(1)"]


def test_get_copies_the_module_with_executable_scripts(cli, tmp_path):
    result = cli("workshops", "get", "so101-first-arm", "--dir", str(tmp_path / "ws"))
    assert result.exit_code == 0
    got = sorted(str(p.relative_to(tmp_path / "ws")).replace(os.sep, "/") for p in (tmp_path / "ws").rglob("*") if p.is_file())
    from solo.hub.catalog import load_workshop_index

    expected = next(w for w in load_workshop_index() if w["id"] == "so101-first-arm")["files"]
    assert got == expected and "README.md" in got
    if os.name != "nt":
        assert os.access(tmp_path / "ws/scripts/06_teleop.sh", os.X_OK)


def test_get_downloads_a_newer_module_listed_by_the_hub(cli, monkeypatch, tmp_path):
    """A module the Hub lists but this CLI doesn't bundle is fetched file by file."""
    import requests

    newer = {"id": "lekiwi-navigation", "title": "LeKiwi nav", "level": "intermediate", "duration_min": 60,
             "robots": ["lekiwi"], "models": [], "skills": [], "steps": [],
             "files": ["README.md", "scripts/01_drive.sh"], "files_base_url": "https://example.test/ws/lekiwi-navigation"}
    payload = {"data": [newer]}
    fetched = []

    class Resp:
        def __init__(self, url):
            self.url, self.status_code, self.headers = url, 200, {"content-type": "application/json"}
            self.content = f"content of {url.rsplit('/', 1)[-1]}".encode()

        def json(self):
            return payload

        def raise_for_status(self):
            pass

    def get(url, **kw):
        fetched.append(url)
        return Resp(url)

    monkeypatch.setattr(requests, "get", get)
    result = cli("workshops", "get", "lekiwi-navigation", "--dir", str(tmp_path / "nav"))
    assert result.exit_code == 0, result.output
    assert fetched[1:] == ["https://example.test/ws/lekiwi-navigation/README.md",
                           "https://example.test/ws/lekiwi-navigation/scripts/01_drive.sh"]
    assert (tmp_path / "nav/scripts/01_drive.sh").read_bytes() == b"content of 01_drive.sh"


@pytest.fixture
def fake_module(tmp_path, monkeypatch):
    """A three-step module in a temp root: the middle step fails."""
    root = tmp_path / "workshops"
    mod = root / "demo"
    (mod / "scripts").mkdir(parents=True)
    steps = []
    for n, (title, code) in enumerate([("one", 0), ("two", 3), ("three", 0)], 1):
        script = mod / "scripts" / f"0{n}_{title}.py"
        script.write_text(f"import pathlib, sys\npathlib.Path('ran.txt').open('a').write('{title}\\n')\nsys.exit({code})\n")
        steps.append({"title": title, "instructions": f"step {title}", "script": f"scripts/{script.name}"})
    (mod / "workshop.json").write_text(json.dumps({"id": "demo", "title": "Demo", "summary": "s", "level": "beginner",
                                                   "duration_min": 1, "robots": [], "models": [], "skills": [],
                                                   "prerequisites": [], "steps": steps}))
    (mod / "README.md").write_text("# Demo\n")
    from solo.commands.workshops import build_index

    (root / "index.json").write_text(build_index(root))
    monkeypatch.setattr("solo.hub.catalog.workshops_root", lambda: root)
    return tmp_path / "ran.txt"


def test_run_stops_at_a_failing_step_and_says_how_to_resume(cli, fake_module):
    result = cli("workshops", "run", "demo", "-y")
    assert result.exit_code == 3
    assert fake_module.read_text(encoding="utf-8") == "one\ntwo\n"
    assert "solo workshops run demo --from 2" in result.output


def test_run_from_step_and_single_step(cli, fake_module):
    assert cli("workshops", "run", "demo", "--from", "3", "-y").exit_code == 0
    assert cli("workshops", "run", "demo", "--step", "1", "-y").exit_code == 0
    assert fake_module.read_text(encoding="utf-8") == "three\none\n"
    assert cli("workshops", "run", "demo", "--step", "9").exit_code == 1


def test_run_asks_before_each_step(cli, fake_module):
    result = cli("workshops", "run", "demo", input="y\ns\nq\n")
    assert result.exit_code == 0
    assert fake_module.read_text(encoding="utf-8") == "one\n"  # ran one, skipped two, quit before three


def test_index_check_flags_a_stale_index(cli, fake_module, tmp_path):
    assert cli("workshops", "index", "--check").exit_code == 0
    (tmp_path / "workshops/demo/workshop.json").write_text(
        (tmp_path / "workshops/demo/workshop.json").read_text(encoding="utf-8").replace('"Demo"', '"Demo 2"'))
    assert cli("workshops", "index", "--check").exit_code == 1
    assert cli("workshops", "index").exit_code == 0
    assert cli("workshops", "index", "--check").exit_code == 0


def test_skills_and_router_workshop_runs_end_to_end(solo_on_path, tmp_path):
    """The hardware-free module, for real: every step's script, through the `solo` executable."""
    env = {**os.environ, "COLUMNS": "200"}
    if not shutil.which("solo-router"):
        env["PATH"] = os.pathsep.join(p for p in env["PATH"].split(os.pathsep) if not (Path(p) / "solo-router").exists())
    proc = subprocess.run([str(solo_on_path), "workshops", "run", "skills-and-router", "-y", "--offline"],
                          capture_output=True, text=True, env=env, timeout=300)
    assert proc.returncode == 0, proc.stdout[-3000:] + proc.stderr[-3000:]
    out = proc.stdout
    assert "so101_inverse_kinematics" in out                  # step 1 lists skills
    assert '"ok": true' in out                                 # steps 2-3 call a skill and run a plan
    assert "ok=True  calls=5" in out and "release(bowl):open" in out  # step 4 executes the plan
    if shutil.which("solo-router"):
        assert "emergency_stop -> safety-controller" in out
        assert "realtime_manipulation ->" in out and "long_horizon_task ->" in out
    assert "Done." in out


def test_step_four_is_deterministic(solo_on_path):
    script = ROOT / "skills-and-router" / "scripts" / "04_route_and_execute.py"
    env = {**os.environ, "PATH": ""}  # no solo-router: only the deterministic part runs
    runs = [subprocess.run([sys.executable, str(script)], capture_output=True, text=True, env=env, timeout=60)
            for _ in range(2)]
    assert runs[0].returncode == 0, runs[0].stderr
    assert runs[0].stdout == runs[1].stdout and "digest=" in runs[0].stdout


@pytest.mark.parametrize("module", MODULES)
def test_lesson_tables_end_before_the_next_paragraph(module):
    """A table row followed directly by text glues that text into the table, on GitHub and on the Hub."""
    lines = (ROOT / module / "README.md").read_text(encoding="utf-8").splitlines()
    in_code = False
    for n, (line, nxt) in enumerate(zip(lines, lines[1:], strict=False), 1):
        in_code ^= line.lstrip().startswith("```")
        if not in_code and line.startswith("|") and nxt.strip() and not nxt.startswith("|"):
            pytest.fail(f"README.md:{n}: add a blank line after the table")

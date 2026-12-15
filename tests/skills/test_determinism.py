"""The contract: same input, same bytes, every time, in every process."""

import ast
import json
import os
import pathlib
import subprocess
import sys

import pytest

from solo.skills import REGISTRY, invoke

ROOT = pathlib.Path(__file__).resolve().parents[2]
HERE = pathlib.Path(__file__).resolve().parent
CASES = json.loads((HERE / "cases.json").read_text())
GOLDEN = json.loads((HERE / "golden.json").read_text())


def test_golden_matches_cases():
    assert len(CASES) == len(GOLDEN)


@pytest.mark.parametrize("i", range(len(CASES)), ids=[f"{c[0]}-{i}" for i, c in enumerate(CASES)])
def test_golden_digest(i):
    name, args = CASES[i]
    env = invoke(name, args)
    assert env["skill"] == GOLDEN[i]["skill"]
    assert env["ok"] == GOLDEN[i]["ok"]
    assert env["digest"] == GOLDEN[i]["digest"], (
        f"{name} changed output. If intended, bump its version and run scripts/update_skill_golden.py")


def test_every_skill_has_a_golden_case():
    assert set(REGISTRY) <= {c[0] for c in CASES}


@pytest.mark.parametrize("name", sorted(REGISTRY))
def test_repeat_calls_are_identical(name):
    for args in REGISTRY[name].examples or [{}]:
        first = json.dumps(invoke(name, args), sort_keys=True)
        for _ in range(3):
            assert json.dumps(invoke(name, args), sort_keys=True) == first


def test_inputs_are_not_mutated():
    for name, args in CASES:
        before = json.dumps(args, sort_keys=True)
        invoke(name, args)
        assert json.dumps(args, sort_keys=True) == before, name


_SCRIPT = """
import json, sys
sys.path.insert(0, {src!r})
from solo.skills import invoke
cases = json.load(open({cases!r}))
print(json.dumps([invoke(n, a)["digest"] for n, a in cases]))
"""


def _digests_in_subprocess(seed):
    code = _SCRIPT.format(src=str(ROOT), cases=str(HERE / "cases.json"))
    env = {**os.environ, "PYTHONHASHSEED": str(seed)}
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def test_same_digests_across_processes_and_hash_seeds():
    expected = [g["digest"] for g in GOLDEN]
    assert _digests_in_subprocess(0) == expected
    assert _digests_in_subprocess(424242) == expected


# ---------------------------------------------------------------- determinism lint

BANNED_IMPORTS = {"random", "secrets", "time", "datetime", "uuid", "os", "socket", "subprocess", "threading",
                  "multiprocessing", "asyncio", "urllib", "http", "requests", "numpy", "torch", "pathlib", "tempfile"}
BANNED_CALLS = {"hash", "id", "open", "input", "eval", "exec", "globals", "vars"}
PURE_FILES = ["core.py", "mathx.py", "plan.py"] + [f"library/{p.name}" for p in (ROOT / "solo/skills/library").glob("*.py")]


@pytest.mark.parametrize("rel", sorted(PURE_FILES))
def test_skill_code_cannot_reach_nondeterminism(rel):
    tree = ast.parse((ROOT / "solo/skills" / rel).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in BANNED_IMPORTS, f"{rel}: import {alias.name}"
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            assert (node.module or "").split(".")[0] not in BANNED_IMPORTS, f"{rel}: from {node.module}"
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in BANNED_CALLS, f"{rel}:{node.lineno} calls {node.func.id}()"
        elif isinstance(node, ast.Global):
            raise AssertionError(f"{rel}:{node.lineno} uses global state")


def test_int_and_float_arguments_digest_the_same():
    a = invoke("so101_inverse_kinematics", {"tip": [0.2, 0, 0.05]})
    b = invoke("so101_inverse_kinematics", {"tip": [0.2, 0.0, 0.05]})
    assert a["digest"] == b["digest"]

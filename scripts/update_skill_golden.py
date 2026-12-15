"""Regenerate tests/skills/golden.json from tests/skills/cases.json.

Run this only when a skill's behaviour changes on purpose, and bump that skill's version.
A golden digest that changes without a version bump means determinism broke.
"""

import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from solo.skills import invoke  # noqa: E402

cases = json.loads((ROOT / "tests" / "skills" / "cases.json").read_text())
golden = []
for name, args in cases:
    env = invoke(name, args)
    golden.append({"skill": name, "ok": env["ok"], "digest": env["digest"]})
(ROOT / "tests" / "skills" / "golden.json").write_text(json.dumps(golden, indent=1) + "\n")
print(f"wrote {len(golden)} golden digests")

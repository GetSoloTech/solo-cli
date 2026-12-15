"""Solo skills: 100% deterministic physical AI skills, callable by an LLM router such as solo-router.

Standard library only, and importing it pulls in nothing else from solo-cli, so it can run on the robot:

    from solo.skills import invoke
    invoke("so101_inverse_kinematics", {"tip": [0.2, 0.0, 0.05]})

From the shell: `solo skills --help`.
"""

from . import library as _library  # noqa: F401  (registers the built-in skills)
from .core import CONTRACT_VERSION, REGISTRY, SkillError, canonical, digest, invoke, skill, tools
from .plan import parse_plan

__version__ = "0.1.0"
__all__ = ["CONTRACT_VERSION", "REGISTRY", "SkillError", "canonical", "digest", "invoke", "parse_plan", "skill",
           "tools", "__version__"]

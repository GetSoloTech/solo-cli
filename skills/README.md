# Agent Skills

Solo's deterministic physical AI skills packaged as [Agent Skills](https://agentskills.io/specification),
in the layout used by [anthropics/skills](https://github.com/anthropics/skills): each folder has a `SKILL.md`
(`name` and `description` frontmatter, then instructions), a `REFERENCE.md` with every schema and a worked
example, and `scripts/run.py` to call the functions in [`solo.skills`](../solo/skills/README.md).

| Skill | Use it to |
| --- | --- |
| [`so101-pick-and-place`](so101-pick-and-place/SKILL.md) | turn a skill-call plan into an SO-101 joint trajectory |
| [`robot-kinematics`](robot-kinematics/SKILL.md) | solve FK/IK in closed form |
| [`motion-trajectories`](motion-trajectories/SKILL.md) | time a move within velocity and acceleration limits |
| [`grasp-synthesis`](grasp-synthesis/SKILL.md) | get pre-grasp, grasp, lift and place poses |
| [`grid-navigation`](grid-navigation/SKILL.md) | plan paths on an occupancy grid |
| [`mobile-base-control`](mobile-base-control/SKILL.md) | PID, differential drive, pure pursuit |
| [`camera-geometry`](camera-geometry/SKILL.md) | go from pixels and boxes to robot coordinates |
| [`robot-safety`](robot-safety/SKILL.md) | stop, and check workspace, collisions and guardrails |

In Claude Code:

```
/plugin marketplace add GetSoloTech/solo-cli
/plugin install physical-ai-skills@solo-cli
```

These folders (except `_template/` and this README) are generated from the code by
`python scripts/build_skills.py`; CI fails if they drift. Do not edit them by hand.

# Plans to motion: deterministic skills with an LLM router

Call deterministic robot skills (IK, trajectories, grasps), turn an LLM plan into exact joint waypoints, and route instructions with solo-router. No robot needed.

**Level:** intermediate · **Time:** ~60 min · **Robots:** so101

```bash
solo workshops get skills-and-router      # copy this module into ./skills-and-router
solo workshops run skills-and-router      # walk through every step
```

## Before you start

- solo-cli installed (no robot or GPU needed)
- Optional: `pip install solo-router` for step 4

## Why deterministic skills

An LLM is good at deciding *what* to do ("pick the cube, put it in the bowl") and bad at computing *how* (joint
angles, timing, limits). Solo skills split the two: the model writes a short plan, and closed-form functions turn it
into exact motion. The same plan gives byte-identical waypoints on every machine, which you can test, cache and
audit.

## The pieces

| Piece | Does |
| --- | --- |
| `solo skills call` | One skill, JSON in, JSON out, with a digest of the result |
| `solo skills plan` | Parses planner text into skill calls and runs them in order, tracking the world state |
| `solo skills verify` | Recomputes every golden case; fails if any output drifts |
| solo-router | Picks the model for each instruction: stop commands go to the on-robot safety controller, planning to a planner |

## Where the router fits

`solo-router route` shows the decision: the signals it read, the decision rule that matched, the model it chose and
why the others were rejected. Step 4 shows the three routes that matter on a robot:

| Instruction | Route | Why |
| --- | --- | --- |
| "plan how to clear the table…" | a planner LLM (on the robot without cloud keys) | long horizon, needs reasoning |
| "pick up the red cube…" with a camera at 30 Hz | a VLA policy (pi0, SmolVLA, ACT) | closed-loop manipulation |
| "stop!" | the deterministic safety controller | never a learned model, never off the robot |

`solo skills router-config --merge router.yaml` adds the skills backend to a router
config, so plans that name skills run here instead of on a model.

## Try next

- Change an object's position so it's out of reach: the plan fails with a clear error instead of a bad motion.
- `solo skills serve` exposes the same skills over HTTP for an agent or another machine.

## Steps

### 1. Explore the skills

Lists the deterministic skills and shows the schema of one. Every skill returns the same output for the same input, on every machine.

Script: [`scripts/01_list_skills.sh`](scripts/01_list_skills.sh)

### 2. Call a skill

Solves inverse kinematics for a tip position 20 cm in front of the base and 5 cm up, then checks the whole library against its golden outputs.

Script: [`scripts/02_call_skill.sh`](scripts/02_call_skill.sh)

### 3. Execute a plan

Feeds planner text (what an LLM would write) to the skills, which turn it into timed joint waypoints and a new world state.

Script: [`scripts/03_run_plan.sh`](scripts/03_run_plan.sh)

### 4. Route, then execute

solo-router sends a long-horizon plan to a planner model, a camera-guided pick to a VLA policy and 'stop!' to the on-robot safety controller. Then the skills execute the plan. Without solo-router it skips straight to the plan.

Script: [`scripts/04_route_and_execute.py`](scripts/04_route_and_execute.py)

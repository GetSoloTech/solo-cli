"""SO-101 pick-and-place skills: move_above, grasp, lift, release, go_home, and a plan executor.

These are the skill calls the solo-router SO-101 demo asks its planner for. Here they are
executed deterministically: each call turns a world state into closed-form IK waypoints and
a new world state. The world state (tip, gripper, what is held, where objects are) is an
explicit argument and an explicit result, so a run can be replayed and audited exactly.
"""

from __future__ import annotations

import math

from ..core import SkillError, skill
from ..mathx import num, nums, obj, require
from .kinematics import SO101, SO101_JOINTS, limit_violations, so101_ik_core

HOME = [0.14, 0.0, 0.17]
HOVER_Z = 0.085          # tip height above free objects
CARRY_Z = 0.12           # tip height while holding something
OBJ_SIZE = 0.025         # default cube edge, m
GRIP_OPEN = 0.046
GRASP_RADIUS = 0.02      # horizontal tolerance for a grasp to catch an object
CONTAINER_WORDS = ("bowl", "bin", "box", "basket", "tray", "cup", "plate")

TASK_SKILLS = ("move_above", "grasp", "lift", "release", "go_home")

STATE = {"type": "object", "additionalProperties": False,
         "description": "world state returned by the previous call; omit to start at home with an open gripper",
         "properties": {"tip": nums("gripper tip [x, y, z], m", 3, 3), "gripper": num("jaw opening, m", minimum=0),
                        "holding": {"type": ["string", "null"], "maxLength": 128}}}
OBJECTS = {"type": "object", "description": "object name -> [x, y, z] centre in the arm base frame, m",
           "additionalProperties": nums("[x, y, z]", 3, 3)}
COMMON = {
    "objects": OBJECTS,
    "state": STATE,
    "containers": {"type": "array", "items": {"type": "string", "maxLength": 128}, "maxItems": 64,
                   "description": "objects that things are put into; default: names containing bowl, bin, box, "
                                  "basket, tray, cup or plate"},
    "max_speed": num("tip speed limit, m/s (solo-router guardrails.max_speed_mps)", exclusiveMinimum=0,
                     default=0.15),
    "hz": num("joint waypoint rate, Hz; 0 returns only the key poses", minimum=0, maximum=1000, default=0),
    "enforce_limits": {"type": "boolean", "default": True},
}


def _is_container(name, containers):
    if containers is not None:
        return name in containers
    return any(w in name for w in CONTAINER_WORDS)


class World:
    def __init__(self, objects, state, containers, max_speed, hz, enforce_limits):
        state = state or {}
        self.objects = {k: list(v) for k, v in sorted((objects or {}).items())}
        self.tip = list(state.get("tip", HOME))
        self.gripper = state.get("gripper", GRIP_OPEN)
        self.holding = state.get("holding")
        require(self.holding is None or self.holding in self.objects, "unknown_object",
                f"state.holding names {self.holding!r}, which is not in objects")
        self.containers = containers
        self.max_speed = max_speed
        self.hz = hz
        self.enforce = enforce_limits
        self.waypoints = []
        self.t = 0.0

    # -- primitives ---------------------------------------------------------
    def joints(self, tip):
        q = so101_ik_core(tip, SO101)
        bad = limit_violations(q)
        require(not (self.enforce and bad), "joint_limit",
                f"pose {[round(c, 4) for c in tip]} exceeds joint limits: " + ", ".join(b["joint"] for b in bad))
        return q

    def go(self, target, label):
        start, q_end = list(self.tip), self.joints(target)
        dist = math.sqrt(sum((b - a) ** 2 for a, b in zip(start, target)))
        dur = max(dist / self.max_speed, 0.1)
        if self.hz > 0:
            n = max(1, int(math.ceil(dur * self.hz - 1e-9)))
            require(len(self.waypoints) + n <= 20000, "too_many_samples", "plan too long at this rate")
            for i in range(1, n + 1):
                tau = i / n
                s = 10 * tau ** 3 - 15 * tau ** 4 + 6 * tau ** 5  # min-jerk along the line
                p = [a + (b - a) * s for a, b in zip(start, target)]
                self._emit(p, self.joints(p) if i < n else q_end, self.t + dur * tau, label)
        else:
            self._emit(list(target), q_end, self.t + dur, label)
        self.t += dur
        self.tip = list(target)
        if self.holding:
            self.objects[self.holding] = [target[0], target[1], target[2]]

    def grip(self, width, label):
        self.gripper = width
        self.t += 0.3
        self._emit(list(self.tip), self.joints(self.tip), self.t, label)

    def _emit(self, tip, joints, t, label):
        self.waypoints.append({"t": t, "tip": tip, "joints": joints, "gripper": self.gripper, "label": label})

    def obj(self, name, skill_name):
        require(bool(name), "invalid_args", f"{skill_name} needs an object name")
        require(name in self.objects, "unknown_object",
                f"{name!r} is not a known object (known: {', '.join(self.objects) or 'none'})")
        return self.objects[name]

    # -- skills -------------------------------------------------------------
    def move_above(self, name):
        p = self.obj(name, "move_above")
        self.go([p[0], p[1], CARRY_Z if self.holding else HOVER_Z], f"move_above({name})")

    def grasp(self, name):
        p = self.obj(name, "grasp")
        require(self.holding is None, "already_holding", f"already holding {self.holding}")
        require(not _is_container(name, self.containers), "not_graspable", f"{name} is a container")
        if math.hypot(self.tip[0] - p[0], self.tip[1] - p[1]) > 0.01:
            self.go([p[0], p[1], HOVER_Z], f"grasp({name}):approach")
        self.go([p[0], p[1], p[2]], f"grasp({name}):descend")
        self.grip(OBJ_SIZE + 0.002, f"grasp({name}):close")
        caught = [k for k, q in self.objects.items() if not _is_container(k, self.containers)
                  and math.hypot(q[0] - self.tip[0], q[1] - self.tip[1]) < GRASP_RADIUS
                  and abs(q[2] - self.tip[2]) < OBJ_SIZE]
        if not caught:
            self.grip(GRIP_OPEN, f"grasp({name}):open")
            raise SkillError("grasp_missed", f"nothing between the jaws at {self.tip}")
        self.holding = name if name in caught else caught[0]

    def lift(self, _name=None):
        self.go([self.tip[0], self.tip[1], CARRY_Z], "lift()")

    def release(self, name):
        label = f"release({name or ''})"
        if name and name != self.holding:
            p = self.obj(name, "release")
            if math.hypot(self.tip[0] - p[0], self.tip[1] - p[1]) > 0.01:
                self.go([p[0], p[1], CARRY_Z], label + ":approach")
        into = None
        for k in self.objects:
            if k != self.holding and _is_container(k, self.containers):
                q = self.objects[k]
                if math.hypot(self.tip[0] - q[0], self.tip[1] - q[1]) < 0.04:
                    into = k
                    break
        if into:
            q = self.objects[into]
            self.go([self.tip[0], self.tip[1], q[2] + 0.075], label + ":lower")
        else:
            self.go([self.tip[0], self.tip[1], OBJ_SIZE / 2 + 0.004], label + ":lower")
        held = self.holding
        self.grip(GRIP_OPEN, label + ":open")
        self.holding = None
        if held:
            if into:
                q = self.objects[into]
                self.objects[held] = [q[0], q[1], q[2] + 0.006 + OBJ_SIZE / 2]
            else:
                self.objects[held] = [self.tip[0], self.tip[1], OBJ_SIZE / 2]
        return into

    def go_home(self, _name=None):
        self.go(list(HOME), "go_home()")

    def state(self):
        return {"tip": self.tip, "gripper": self.gripper, "holding": self.holding}

    def summary(self):
        return {"state": self.state(), "objects": self.objects, "waypoints": self.waypoints,
                "duration": self.t, "joint_names": SO101_JOINTS}


def run(calls, objects, state, containers, max_speed, hz, enforce_limits):
    w = World(objects, state, containers, max_speed, hz, enforce_limits)
    steps = []
    for i, call in enumerate(calls):
        name, arg = call["skill"], (call.get("args") or {}).get("object")
        before = len(w.waypoints)
        try:
            require(name in TASK_SKILLS, "unknown_skill", f"{name!r} is not an SO-101 task skill")
            extra = getattr(w, name)(arg)
        except SkillError as exc:
            steps.append({"index": i, "skill": name, "object": arg, "ok": False,
                          "error": {"code": exc.code, "message": exc.message}})
            out = w.summary()
            out.update(completed=False, failed_step=i, steps=steps,
                       action={"type": "hold", "hold_position": True, "reason": f"{name} failed: {exc.message}"})
            return out
        step = {"index": i, "skill": name, "object": arg, "ok": True, "waypoints": [before, len(w.waypoints)]}
        if name == "release":
            step["into"] = extra
        steps.append(step)
    out = w.summary()
    out.update(completed=True, failed_step=None, steps=steps,
               action={"type": "joint_trajectory", "joint_names": SO101_JOINTS,
                       "points": [{"t": p["t"], "positions": p["joints"], "gripper": p["gripper"]}
                                  for p in w.waypoints]})
    return out


def _single(name, needs_object):
    props = dict(COMMON)
    req = ["objects"]
    if needs_object:
        props["object"] = {"type": "string", "maxLength": 128, "description": "object name, as in objects"}
        req.append("object")
    else:
        props["object"] = {"type": "string", "maxLength": 128, "description": "ignored", "default": ""}
    return obj(props, req)


_DOCS = {
    "move_above": ("Move the SO-101 gripper above an object (hover height, or carry height while holding).", True),
    "grasp": ("Descend onto an object, close the gripper and pick it up. Fails with grasp_missed if nothing "
              "ends up between the jaws.", True),
    "lift": ("Raise the gripper straight up to carry height.", False),
    "release": ("Release the held object: over a container it drops inside, otherwise it is set down on the "
                "table. With a container name, moves over it first.", False),
    "go_home": ("Return the SO-101 gripper to its home pose.", False),
}


def _make(name, doc, needs_object):
    @skill(name, category="so101", embodiments=("so101", "so100"), params=_single(name, needs_object),
           description=doc + " Deterministic: returns IK joint waypoints and the new world state.")
    def _fn(objects, state=None, containers=None, max_speed=0.15, hz=0, enforce_limits=True, object=""):  # noqa: A002
        out = run([{"skill": name, "args": {"object": object or None}}], objects, state, containers, max_speed, hz,
                  enforce_limits)
        if not out["completed"]:
            err = out["steps"][-1]["error"]
            raise SkillError(err["code"], err["message"])
        return out

    return _fn


for _n, (_d, _o) in _DOCS.items():
    _make(_n, _d, _o)


@skill("so101_execute_plan", category="so101", embodiments=("so101", "so100"),
       description="Execute a whole SO-101 pick-and-place plan, given as planner text (one skill call per line, "
                   "e.g. 'move_above(red_cube)') or as a list of calls. Stops at the first failing step and "
                   "returns a hold action instead of guessing.",
       params=obj({**COMMON,
                   "plan": {"type": "string", "maxLength": 20000, "description": "planner output text"},
                   "calls": {"type": "array", "maxItems": 256, "items": {
                       "type": "object", "required": ["skill"], "additionalProperties": False,
                       "properties": {"skill": {"type": "string", "enum": list(TASK_SKILLS)},
                                      "args": {"type": "object", "additionalProperties": False,
                                               "properties": {"object": {"type": "string", "maxLength": 128}}}}}}},
                  ["objects"]),
       examples=({"objects": {"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.18, -0.08, 0.0]},
                  "plan": "move_above(red_cube)\ngrasp(red_cube)\nlift()\nmove_above(bowl)\nrelease(bowl)\ngo_home()"},))
def so101_execute_plan(objects, max_speed, hz, enforce_limits, state=None, containers=None, plan=None, calls=None):
    from ..plan import parse_plan

    require((plan is None) != (calls is None), "invalid_args", "give exactly one of plan or calls")
    parse_errors = []
    if plan is not None:
        parsed = parse_plan(plan, allowed=set(TASK_SKILLS))
        calls, parse_errors = parsed["calls"], parsed["errors"]
    require(bool(calls), "empty_plan", "no SO-101 skill calls found in the plan")
    out = run(calls, objects, state, containers, max_speed, hz, enforce_limits)
    out["parse_errors"] = parse_errors
    return out

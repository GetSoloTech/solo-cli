<div align="center">

<img src="media/solo-banner.png" alt="Solo Tech" width="440">

# Solo CLI

### The command line for Physical AI

**Calibrate, teleoperate, record, train and deploy robot policies, pull robots, models, skills and<br>hands-on workshops from Solo Hub, and give LLM agents deterministic robot skills, from one terminal.**

[![PyPI Version](https://img.shields.io/pypi/v/solo-cli)](https://pypi.org/project/solo-cli/)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/license/apache-2-0)
[![Discord](https://img.shields.io/badge/Discord-join-5865F2?logo=discord&logoColor=white)](https://discord.gg/8kR5VvATUq)
[![GitHub Clones](https://img.shields.io/badge/dynamic/json?color=success&label=Clones&query=count&url=https://gist.githubusercontent.com/zeeshaan-ai/f101f5082040007e7b9679a02f48ea1a/raw/clones.json&logo=github)](https://github.com/GetSoloTech/solo-cli)
[![GitHub Views](https://img.shields.io/badge/dynamic/json?color=success&label=Views&query=count&url=https://gist.githubusercontent.com/zeeshaan-ai/f101f5082040007e7b9679a02f48ea1a/raw/views.json&logo=github)](https://github.com/GetSoloTech/solo-cli)

[Quickstart](#quickstart) ·
[Robots](#robots-from-unboxing-to-autonomy) ·
[Skills](#deterministic-skills) ·
[Workshops](#workshops) ·
[Solo Hub](#solo-hub-robots-models-skills-workshops) ·
[Swarm](#models-and-the-swarm-solo-router) ·
[Agents](#for-ai-agents) ·
[Docs](https://docs.getsolo.tech)

</div>

<table>
  <tr>
    <td align="center" width="50%">
      <a href="media/demos/solo-cli-walkthrough.mp4"><img src="media/demos/solo-cli-walkthrough.gif" alt="Solo CLI walkthrough: solo setup, then solo robo calibrate, teleop, record, train and inference on an SO-101 arm" width="100%"></a>
      <br><b>From unboxing to autonomy in six commands</b>
    </td>
    <td align="center" width="50%">
      <a href="media/demos/solo-skills-demo.mp4"><img src="media/demos/solo-skills-demo.gif" alt="An LLM plan, move_above, grasp, lift, release, go_home, executed by solo skills as a deterministic SO-101 joint trajectory that puts the red cube in the bowl" width="100%"></a>
      <br><b>An LLM decides what. Solo skills decide exactly how.</b>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <a href="media/demos/solo-workshops-demo.mp4"><img src="media/demos/solo-workshops-demo.gif" alt="solo workshops run skills-and-router: each step explained and run, solo-router sends a plan to a planner, a camera-guided pick to a VLA and stop to the safety controller, then the SO-101 executes the plan" width="100%"></a>
      <br><b>Workshops: learn Physical AI by running it</b>
    </td>
    <td align="center" width="50%">
      <a href="media/demos/solo-hub-tour.mp4"><img src="media/demos/solo-hub-tour.gif" alt="solo robots show, solo workshops list and get in the terminal next to the matching Solo Hub pages, then solo serve pointing to solo-router" width="100%"></a>
      <br><b>Robots, models, skills and workshops from Solo Hub</b>
    </td>
  </tr>
</table>

<p align="center"><sub>Click a clip for the full-quality MP4. All four are rendered with <a href="https://github.com/heygen-com/hyperframes">HyperFrames</a> from real solo-cli output: the terminals show captured runs, and the arm moves along the exact trajectory <code>solo skills plan</code> returns (digest <code>6d9f7451…</code>). Sources: <a href="media/videos/">media/videos</a>.</sub></p>

---

## Why Solo CLI

Physical AI means a lot of tools that rarely fit together: motor buses and calibration files, teleop rigs, dataset
formats, training scripts and, now, LLM agents that want to drive the robot. Solo CLI puts the whole loop behind one
command, `solo`, running on your own hardware, and keeps the assets in [Solo Hub](https://hub.getsolo.tech): robots,
models, skills and workshops. Serving and routing LLMs/VLMs is [solo-router](https://github.com/ddiddi/solo-router)'s job.

<table>
  <tr>
    <td width="25%" valign="top"><h3>🦾 Robots</h3><code>solo robo</code><br><br>Motor setup, calibration, teleoperation, LeRobot dataset recording, policy training and on-arm inference for SO100/SO101, Koch, RealMan and bimanual YAM arms.</td>
    <td width="25%" valign="top"><h3>🧠 Policies</h3><code>solo robo --train</code><br><br>Train SmolVLA, ACT, PI0.5 or GR00T on your own demonstrations and push them to the Hugging Face Hub, then run them with <code>--inference</code>.</td>
    <td width="25%" valign="top"><h3>📐 Skills</h3><code>solo skills</code><br><br>34 deterministic skills: closed-form IK, trajectories, grasps, path planning and safety checks. Same input, same motion, with a digest per call.</td>
    <td width="25%" valign="top"><h3>🎓 Workshops</h3><code>solo workshops</code><br><br>Hands-on modules from the Solo Seven workshops and build-a-thons: a lesson plus scripts that run each step, from unboxing an arm to fine-tuning a VLA.</td>
  </tr>
</table>

```mermaid
flowchart LR
    you(["You, or an LLM agent"]) --> solo{{"solo"}}
    solo -->|robo| arms["Robot arms<br/>SO100/SO101 · Koch · RealMan"]
    solo -->|"robo --record / --train"| hub[("Hugging Face Hub<br/>datasets · policies")]
    hub -->|"robo --inference"| arms
    solo -->|skills| skills["Deterministic skills<br/>IK · trajectories · grasps · safety"]
    skills -.->|joint trajectories for your controller| arms
    solo -->|"robots · models · skills · workshops"| solohub[("Solo Hub")]
    solohub -->|"solo models download"| arms
    skills -.->|"skills backend"| router["solo-router<br/>LLM/VLM routing · serving"]
```

## Quickstart

```bash
# Prerequisites: Git LFS and uv (see Installation below)
git clone https://github.com/GetSoloTech/solo-cli.git && cd solo-cli
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -e .

solo setup                    # HuggingFace + Solo Hub login, hardware check, pick your robot
solo workshops run so101-first-arm   # a guided module: USB setup, motor IDs, calibration, teleop
```

No robot on your desk yet? Skills run anywhere, with nothing but Python:

```bash
solo skills plan "move_above(red_cube)
grasp(red_cube)
lift()
move_above(bowl)
release(bowl)
go_home()" --objects '{"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.18, -0.08, 0.0]}'
```

> [!NOTE]
> `pip install solo-cli` gets the latest PyPI release (0.6.1). `solo skills`, `solo workshops` and the Solo Hub
> commands are newer than that release, so install from source as above to get them.

## Robots: from unboxing to autonomy

Six commands take an arm from the box to running a learned policy. Each step remembers its settings, so `-y` reuses them next time.

| | Command | What happens |
|---|---|---|
| 1 | `solo setup` | Saves your HuggingFace login, checks CPU, memory and GPU (for training), records your robot and logs in to Solo Hub. |
| 2 | `solo robo --calibrate all` | Calibrates every joint of your leader and follower arms. Run `solo robo --motors all` first on a new arm to set motor IDs. |
| 3 | `solo robo --teleop` | Move the leader by hand; the follower mirrors it in real time, with your cameras on screen. |
| 4 | `solo robo --record` | Records teleoperated episodes as a LeRobot dataset, kept locally or pushed to the Hugging Face Hub. |
| 5 | `solo robo --train` | Trains a SmolVLA, ACT, PI0, PI0.5 or GR00T N1.5 policy on that dataset and pushes it to the Hub. |
| 6 | `solo robo --inference` | Runs your trained policy, or any policy on the Hub, on the follower arm. |

**Supported hardware**

| Robot | Motors | Connection |
|---|---|---|
| SO100 / SO101 | Feetech STS3215 | USB serial; leader (5 V) and follower (12 V) detected automatically |
| Koch | Dynamixel | USB serial |
| RealMan | Industrial arm, SO101 leader | Network |
| Bimanual variants | Two leaders driving two followers | USB serial |
| I2RT YAM (bimanual) | Two followers, two leader arms with teaching handles | CAN bus; `pip install "solo-cli[yam]"` |

Cameras: OpenCV and Intel RealSense, mapped to viewing angles and shown during teleop, recording and inference.

```bash
solo robo --scan                 # find connected motors on every serial port
solo robo --diagnose             # detailed connection diagnostics
solo robo --setup-usb            # Linux: udev rules + dialout group; macOS: driver check
solo robo --teleop -y            # reuse saved settings, skip the prompts

# Replay a recorded episode
solo robo --replay --dataset <repo_id> --episode 0
```

More: [Solo Robo docs](solo/commands/robots/lerobot/README.md).

## Deterministic skills

An LLM is good at deciding *what* to do. It shouldn't be the thing deciding how many radians the elbow turns.
`solo skills` gives agents 34 physical AI skills with exact answers. Every one is a pure function with a JSON schema:
the same input gives the same output, byte for byte, and every call returns a SHA-256 digest you can replay and audit.

| Category | Skills |
|---|---|
| **SO-101 pick and place** | `move_above` · `grasp` · `lift` · `release` · `go_home` · `so101_execute_plan` |
| **Kinematics** | `so101_inverse_kinematics` · `so101_forward_kinematics` · `dh_forward_kinematics` · `planar_2link_ik` |
| **Motion** | `joint_trajectory` · `trapezoidal_profile` · `min_jerk_trajectory` · `cartesian_path` |
| **Grasp** | `top_down_grasp` · `place_pose` |
| **Navigation** | `astar_grid` · `inflate_obstacles` |
| **Control** | `pid_step` · `pure_pursuit` · `diff_drive_wheel_speeds` · `diff_drive_odometry` |
| **Geometry** | `bbox_ground_point` · `deproject_pixel` · `project_point` · `compose_poses` · `invert_pose` · `transform_points` · `euler_to_quat` · `quat_to_euler` |
| **Safety** | `emergency_stop` · `workspace_check` · `sphere_collision_check` · `apply_guardrails` |

```bash
solo skills list        # browse by category
solo skills tools       # OpenAI tools array for function calling
solo skills serve       # HTTP :8300; solo-router action backend on /act
solo skills verify      # run every example twice, compare digests

# One exact answer, with a SHA-256 digest
solo skills call so101_inverse_kinematics '{"tip": [0.2, 0.0, 0.05]}'
```

When a plan can't be done (out of reach, past a joint limit, an unknown object, a missed grasp), the skill returns a
structured error and a `hold` action instead of a guess. Plug it into [solo-router](https://github.com/ddiddi/solo-router)
with `solo skills router-config --merge router.yaml`, and plans that name skills route to this deterministic backend
while natural language still goes to your VLA.

More: [Solo Skills docs](solo/skills/README.md).

## Workshops

The Solo Seven workshops, build-a-thons and Robotics Gym sessions, as modules you can run at home. Each one is a
written lesson (why each step exists, what can go wrong) plus numbered scripts that call `solo`. `solo workshops run`
explains a step, shows its commands and runs them when you say so.

| Module | Level | Robot | You'll do |
|---|---|---|---|
| `so101-first-arm` | beginner, ~90 min | SO-101 | USB permissions, port scan, motor IDs, calibration, teleop |
| `skills-and-router` | intermediate, ~60 min | none needed | Call deterministic skills, turn an LLM plan into joint waypoints, route with solo-router |
| `so101-imitation-learning` | intermediate, ~3 h | SO-101 | Record demonstrations, replay one, train SmolVLA or ACT, run it on the arm |
| `yam-bimanual-vla` | advanced, ~4 h | I2RT YAM | Bring up CAN, teleop two arms, record 14-D data, fine-tune PI0.5 or GR00T |

```bash
solo workshops list --robot so101        # modules for your robot
solo workshops show so101-first-arm      # read the lesson
solo workshops run skills-and-router     # step by step; --step N, --from N, --dry-run, -y
solo workshops get so101-first-arm       # copy the lesson and scripts into ./so101-first-arm to edit
```

Modules live in [`solo/workshops/`](solo/workshops/) and ship with the CLI, so their scripts always match your installed
commands. A test runs every script through the real command tree, so a renamed flag can't break a workshop silently.
New module? Add a folder with `workshop.json`, `README.md` and `scripts/`, then run `solo workshops index`.

## Solo App in your browser

`solo ui` opens [Solo App](https://app.getsolo.tech), the WebGPU web app, connected to this machine. There's no
desktop app to install: the CLI starts a bridge on `127.0.0.1` and opens the browser already paired.

```bash
solo swarm join --engine vllm    # optional: a local engine Solo App can chat with (node API on :8899)
solo ui                          # opens app.getsolo.tech, paired with this machine
solo ui --no-browser             # print the link instead (headless or remote shells)
solo ui --engine ollama --url http://127.0.0.1:11434/v1   # chat with a specific engine
```

Solo App then shows this machine's hardware, its local engine and the swarm node, and can send chat requests to
that engine. The bridge answers only Solo App's origin and requests carrying the one-time token from the link
(kept in the URL fragment, so it never reaches a server), and it never shares your Solo Hub token. Chrome asks
once to let the site reach devices on your local network: choose Allow. Press Ctrl+C to disconnect. For local
development, `SOLO_APP_URL=http://localhost:3000 solo ui`.

## Solo Hub: robots, models, skills, workshops

[hub.getsolo.tech](https://hub.getsolo.tech) is where Solo's assets live. The CLI reads it, and falls back to the
copy it ships with when you're offline.

```bash
solo login                               # device-code login (--force to re-authenticate); solo whoami, solo logout

solo robots list                         # robots, the solo robo types that drive them, policies they train
solo robots show so101                   # one robot: policies, skill packs, workshops, where to start

solo models list -q act                  # Hub models (--visibility private for your organization's)
solo models show org/model_name          # type, framework, size, license, status
solo models download org/model_name      # or solo:org/model_name; --local-dir ./my-models
solo models status org/model_name        # training status of a model on Solo Hub
solo models finetune gen|run|status      # synthetic data and LoRA finetuning

solo skills list                         # deterministic skills (above)
solo workshops list                      # hands-on modules (above)
```

## Models and the swarm: solo-router

Running LLMs and VLMs (vLLM, Ollama, llama.cpp, SGLang), routing between them and the cloud, and sharing GPUs is
[solo-router](https://github.com/ddiddi/solo-router) and its `solo-swarm` node, which also bill cloud planning to
Solo Hub credits. `solo swarm` drives that node from here: it shares your local model with the
[solo-swarm](https://github.com/ddiddi/solo-router/tree/main/swarm) network and gives you an OpenRouter-compatible API
backed by everyone else's machines. Serving earns credit, and credit pays for the inference you use.

```bash
solo swarm install                                   # the solo-swarm binary (prebuilt, checksum-verified)
solo-swarm local launch vllm --model Qwen/Qwen3-8B   # start an engine (or use one that's already running)
solo swarm join --bootstrap <peer>:7470              # share it (finds running engines; or --engine vllm --url ...)
solo swarm connect claude-code                       # or codex, opencode, kilo, hermes, goose
solo swarm wallet                                    # credit, level, and what each model pays
solo swarm privacy test "mail jane@example.com"      # what a peer would see: mail [EMAIL_1]
solo swarm leave
```

Peer links are encrypted, and emails, keys and your own terms are replaced with placeholders before a request
reaches a peer. `solo swarm join --no-share` uses the swarm without serving (grace credit only), and `--dry-run`
prints what would run.

solo-cli no longer starts model servers itself. The old commands still exist for one release: they print the
replacement and exit with status 2.

| Before | Now |
|---|---|
| `solo serve -s vllm -m <model>` | `solo-swarm local launch vllm --model <model>`, then `solo swarm join --engine vllm` |
| `solo status` | `solo swarm status` · `solo models status <org/model>` for training |
| `solo list` | `solo-router models` · `solo models list` for Solo Hub |
| `solo test` | `solo swarm chat "say hello"` · `solo-router run "say hello"` |
| `solo stop` / `solo benchmark` | `solo swarm leave` · `solo-swarm bench` |
| `solo download` / `solo setup-usb` | `solo models download` / `solo robo --setup-usb` (old names still work) |

## For AI agents

Let an agent drive the robot loop, in plain conversation or through tools:

| | What it does | Get it |
|---|---|---|
| [`solo-cli-guide`](https://clawhub.ai/skills/solo-cli-guide) | Step-by-step tutor: walks you through each command and waits for your confirmation | `clawhub install solo-cli-guide` ([OpenClaw](https://openclaw.ai)) |
| [`solo-impl`](https://clawhub.ai/skills/solo-impl) | Autonomous executor: runs every command for you | `clawhub install solo-impl` ([OpenClaw](https://openclaw.ai)) |
| [Agent Skills](skills/) | `SKILL.md` folders for Claude and other agents, in the [anthropics/skills](https://github.com/anthropics/skills) layout | `/plugin marketplace add GetSoloTech/solo-cli` in Claude Code |
| `solo skills tools` | Every skill as an OpenAI-compatible tool definition | `solo skills serve`, then `POST /v1/tool_calls` |

## All commands

| Command | What it does |
|---|---|
| `solo setup` | HuggingFace and Solo Hub login, hardware check, your robot; saves `~/.solo/config.json` |
| `solo robo` | USB setup, motor setup, calibration, teleop, recording, training, replay and inference (`--setup-usb`, `--motors`, `--calibrate`, `--teleop`, `--record`, `--train`, `--inference`, `--replay`, `--scan`, `--diagnose`) |
| `solo robots` | Robots on Solo Hub: `list`, `show` |
| `solo models` | Models on Solo Hub: `list`, `show`, `download`, `status`, `finetune` |
| `solo skills` | Deterministic skills: `list`, `show`, `call`, `plan`, `tools`, `serve`, `verify`, `router-config` |
| `solo workshops` | Hands-on modules: `list`, `show`, `get`, `run` |
| `solo ui` | Open Solo App (app.getsolo.tech) in the browser, connected to this machine |
| `solo swarm` | Share a local model with the solo-swarm network: `install`, `join`, `leave`, `status`, `wallet`, `network`, `leaderboard`, `privacy`, `connect`, `chat` |
| `solo login` / `logout` / `whoami` | Solo Hub authentication and account info |

## Solo Tech in the wild

<table>
  <tr>
    <td align="center"><img src="media/LeRobot_Chess.png" alt="LeRobot chess match" title="LeRobot Chess Match" width="375" height="225"><br><sub>LeRobot chess match</sub></td>
    <td align="center"><img src="media/LeRobot_Writer.png" alt="LeRobot writing" title="LeRobot Author" width="375" height="225"><br><sub>LeRobot author</sub></td>
  </tr>
</table>

| | Where | What |
|---|---|---|
| 🤖 | [Physical AI Hack 2026](https://luma.com/8ca2z1rr) | 1,000+ builders fine-tuning and deploying VLAs on Unitree G1, OpenDroid R1D2/R2D3, Open Duck Mini, SO-101 and LeKiwi, presented by Solo Tech. |
| 🦾 | [Robot Build-a-thon on X](https://x.com/GetSoloTech/status/1965085349014880552) | Teams assemble SO-101 arms from scratch, then deploy models to them with Solo. |
| 🏋️ | [AI & Robotics Gym on X](https://x.com/Solo__Tech/status/2010001089198993616) | Real robots, real sensor data and real physics: deploy, train and iterate on Physical AI at [gym.getsolo.tech](https://gym.getsolo.tech). |
| 🎙️ | [Scaling Laws podcast (Lawfare)](https://www.lawfaremedia.org/article/scaling-laws--founders---founders--dhruv-diddi-of-solo-tech) | Founder Dhruv Diddi on moving AI models off the cloud and onto robots and edge devices. |
| 🎙️ | [Beyond the Bench podcast](https://podcast.app/beyond-the-bench-p6247093) | How vision-language-action models let robots see, understand and act. |

Follow along: [X @GetSoloTech](https://x.com/GetSoloTech) · [X @Solo__Tech](https://x.com/Solo__Tech) · [LinkedIn](https://www.linkedin.com/company/get-solo-tech/) · [Discord](https://discord.gg/8kR5VvATUq) · [Substack](https://getsolotech.substack.com/). Built something with Solo CLI? Open a PR adding your clip here.

## Installation

<details>
<summary><b>Git LFS</b> (required)</summary>

Solo CLI depends on [solo-bot](https://github.com/GetSoloTech/solo-bot), which uses Git LFS.

```bash
brew install git-lfs                # macOS
sudo apt-get install git-lfs        # Ubuntu / Debian
winget install GitHub.GitLFS        # Windows

git lfs install                     # once
```

</details>

<details>
<summary><b>uv package manager</b> (recommended)</summary>

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh                                     # macOS & Linux
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"  # Windows PowerShell
```

</details>

```bash
uv venv --python 3.12
source .venv/bin/activate           # Windows: .venv\Scripts\activate
git clone https://github.com/GetSoloTech/solo-cli.git
cd solo-cli
uv pip install -e .
```

<details>
<summary><b>Configuration</b>: <code>~/.solo/config.json</code></summary>

`solo setup` writes this file; `solo robo` adds ports, arm IDs and calibration under `lerobot`.

```json
{
    "hugging_face": {"username": "you", "token": "hf_..."},
    "hardware": {
        "use_gpu": true,
        "gpu_vendor": "NVIDIA",
        "gpu_model": "NVIDIA GeForce RTX 4090",
        "compute_backend": "CUDA",
        "os": "Linux"
    },
    "lerobot": {
        "robot_type": "so101",
        "leader_port": "/dev/ttyACM0",
        "follower_port": "/dev/ttyACM1"
    }
}
```

</details>

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/name`)
3. Commit your changes (`git commit -m 'Add feature'`)
4. Push the branch (`git push origin feature/name`)
5. Open a pull request

`python -m pytest tests/cli tests/skills` runs without a robot or GPU. Questions and demos are welcome on
[Discord](https://discord.gg/8kR5VvATUq).

## License

Apache 2.0. See [LICENSE](LICENSE).

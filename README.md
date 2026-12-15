<div align="center">

<img src="media/solo-banner.png" alt="Solo Tech" width="440">

# Solo CLI

### The command line for Physical AI

**Calibrate, teleoperate, record, train and deploy robot policies, serve models on the edge,<br>and give LLM agents deterministic robot skills, from one terminal.**

[![PyPI Version](https://img.shields.io/pypi/v/solo-cli)](https://pypi.org/project/solo-cli/)
[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/downloads/)
[![License: Apache 2.0](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](https://opensource.org/license/apache-2-0)
[![Discord](https://img.shields.io/badge/Discord-join-5865F2?logo=discord&logoColor=white)](https://discord.gg/8kR5VvATUq)
[![GitHub Clones](https://img.shields.io/badge/dynamic/json?color=success&label=Clones&query=count&url=https://gist.githubusercontent.com/zeeshaan-ai/f101f5082040007e7b9679a02f48ea1a/raw/clones.json&logo=github)](https://github.com/GetSoloTech/solo-cli)
[![GitHub Views](https://img.shields.io/badge/dynamic/json?color=success&label=Views&query=count&url=https://gist.githubusercontent.com/zeeshaan-ai/f101f5082040007e7b9679a02f48ea1a/raw/views.json&logo=github)](https://github.com/GetSoloTech/solo-cli)

[Quickstart](#quickstart) ·
[Robots](#robots-from-unboxing-to-autonomy) ·
[Skills](#deterministic-skills) ·
[Models](#models-on-your-hardware) ·
[Solo Hub](#solo-hub) ·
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
</table>

<p align="center"><sub>Click a clip for the full-quality MP4. Both are rendered with <a href="https://github.com/heygen-com/hyperframes">HyperFrames</a> from real solo-cli output: the arm moves along the exact trajectory <code>solo skills plan</code> returns (digest <code>6d9f7451…</code>). Sources: <a href="media/videos/">media/videos</a>.</sub></p>

---

## Why Solo CLI

Physical AI means a lot of tools that rarely fit together: motor buses and calibration files, teleop rigs, dataset
formats, training scripts, model servers and, now, LLM agents that want to drive the robot. Solo CLI puts the whole
loop behind one command, `solo`, running on your own hardware.

<table>
  <tr>
    <td width="25%" valign="top"><h3>🦾 Robots</h3><code>solo robo</code><br><br>Motor setup, calibration, teleoperation, LeRobot dataset recording, policy training and on-arm inference for SO100/SO101, Koch and RealMan arms.</td>
    <td width="25%" valign="top"><h3>🧠 Policies</h3><code>solo robo --train</code><br><br>Train SmolVLA, ACT or PI0 on your own demonstrations and push them to the Hugging Face Hub, then run them with <code>--inference</code>.</td>
    <td width="25%" valign="top"><h3>📐 Skills</h3><code>solo skills</code><br><br>34 deterministic skills: closed-form IK, trajectories, grasps, path planning and safety checks. Same input, same motion, with a digest per call.</td>
    <td width="25%" valign="top"><h3>⚡ Models</h3><code>solo serve</code><br><br>Run LLMs and VLMs locally on Ollama, vLLM or llama.cpp, tuned to your CUDA, ROCm, Metal or CPU hardware, behind an OpenAI-compatible API.</td>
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
    solo -->|serve| models["Local models<br/>Ollama · vLLM · llama.cpp"]
    solo -->|"login / download"| solohub[("Solo Hub")]
```

## Quickstart

```bash
# Prerequisites: Git LFS and uv (see Installation below)
git clone https://github.com/GetSoloTech/solo-cli.git && cd solo-cli
uv venv --python 3.12 && source .venv/bin/activate
uv pip install -e .

solo setup                    # detect hardware, pick a model server, save ~/.solo/config.json
solo robo --calibrate all     # plug in your arms and go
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
> `pip install solo-cli` gets the latest PyPI release (0.6.1). `solo skills` is newer than that release, so install
> from source as above to get it.

## Robots: from unboxing to autonomy

Six commands take an arm from the box to running a learned policy. Each step remembers its settings, so `-y` reuses them next time.

| | Command | What happens |
|---|---|---|
| 1 | `solo setup` | Detects CPU, memory and GPU (CUDA, ROCm, Metal or CPU-only), picks a model server and saves `~/.solo/config.json`. |
| 2 | `solo robo --calibrate all` | Calibrates every joint of your leader and follower arms. Run `solo robo --motors all` first on a new arm to set motor IDs. |
| 3 | `solo robo --teleop` | Move the leader by hand; the follower mirrors it in real time, with your cameras on screen. |
| 4 | `solo robo --record` | Records teleoperated episodes as a LeRobot dataset, kept locally or pushed to the Hugging Face Hub. |
| 5 | `solo robo --train` | Trains a SmolVLA, ACT or PI0 policy on that dataset and pushes it to the Hub. |
| 6 | `solo robo --inference` | Runs your trained policy, or any policy on the Hub, on the follower arm. |

**Supported hardware**

| Robot | Motors | Connection |
|---|---|---|
| SO100 / SO101 | Feetech STS3215 | USB serial; leader (5 V) and follower (12 V) detected automatically |
| Koch | Dynamixel | USB serial |
| RealMan | Industrial arm, SO101 leader | Network |
| Bimanual variants | Two leaders driving two followers | USB serial |

Cameras: OpenCV and Intel RealSense, mapped to viewing angles and shown during teleop, recording and inference.

```bash
solo robo --scan                 # find connected motors on every serial port
solo robo --diagnose             # detailed connection diagnostics
solo setup-usb                   # Linux: udev rules + dialout group; macOS: driver check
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

## Models on your hardware

`solo setup` reads your hardware and picks the right server and backend. `solo serve` then runs the model locally
behind an OpenAI-compatible API (Docker required).

```bash
solo serve --server ollama --model llama3.2:1b     # or --server vllm / llama.cpp, any HF repo or local .gguf
solo status                                        # running models, system status and config
solo test                                          # end-to-end inference check
solo list                                          # models in your Hugging Face cache and Ollama
solo stop                                          # stop everything (or --name ollama)
```

<details>
<summary><b>API examples</b></summary>

vLLM and llama.cpp (OpenAI-compatible):

```bash
curl http://localhost:5070/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{
    "model": "llama3.2",
    "messages": [{"role": "user", "content": "Analyze sensor data"}],
    "tools": [{"type": "mcp", "name": "VitalSignsMCP"}]
  }'
```

Ollama:

```bash
curl http://localhost:5070/api/chat -d '{
  "model": "llama3.2",
  "messages": [{"role": "user", "content": "why is the sky blue?"}]
}'
```

References: [OpenAI API](https://platform.openai.com/docs/api-reference/introduction) · [Ollama API](https://docs.ollama.com/api)

</details>

## Share it: the swarm

`solo swarm join` shares the model `solo serve` is running with the [solo-swarm](https://github.com/ddiddi/solo-router/tree/main/swarm)
network and gives you an OpenRouter-compatible API backed by everyone else's machines. Serving earns credit, and
credit pays for the inference you use.

```bash
solo serve --server vllm --model unsloth/Llama-3.2-1B-Instruct
solo swarm install                      # the solo-swarm binary (prebuilt, checksum-verified)
solo swarm join --bootstrap <peer>:7470 # share the served model, start a node
solo swarm connect claude-code          # or codex, opencode, kilo, hermes, goose
solo swarm wallet                       # credit, level, and what each model pays
solo swarm privacy test "mail jane@example.com"   # what a peer would see: mail [EMAIL_1]
solo swarm leave
```

Peer links are encrypted, and emails, keys and your own terms are replaced with placeholders before a request
reaches a peer. `solo swarm join --no-share` uses the swarm without serving (grace credit only), and
`--dry-run` prints what would run.

## Solo App in your browser

`solo ui` opens [Solo App](https://app.getsolo.tech), the WebGPU web app, connected to this machine. There's no
desktop app to install: the CLI starts a bridge on `127.0.0.1` and opens the browser already paired.

```bash
solo serve --server ollama --model llama3.2   # optional: lets Solo App chat with this model
solo ui                                        # opens app.getsolo.tech, paired with this machine
solo ui --no-browser --port 41414              # print the link instead (headless or remote shells)
```

Solo App then shows this machine's hardware, the model `solo serve` runs, and the swarm node, and can send chat
requests to that model. The bridge answers only Solo App's origin and requests carrying the one-time token from
the link (kept in the URL fragment, so it never reaches a server), and it never shares your Solo Hub token.
Press Ctrl+C to disconnect. For local development, `SOLO_APP_URL=http://localhost:3000 solo ui`.

## Solo Hub

Log in, pull tuned models for your organization and check training runs, from the terminal.

```bash
solo login                                      # device-code login (--force to re-authenticate)
solo whoami                                     # profile, organization and subscription
solo download org/model_name                    # or solo:org/model_name; --local-dir ./my-models
solo status org/model_name                      # training status of a model on Solo Hub
solo logout
```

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
| `solo setup` | Detect hardware, choose a model server, save `~/.solo/config.json` |
| `solo robo` | Motor setup, calibration, teleop, recording, training, replay and inference (`--motors`, `--calibrate`, `--teleop`, `--record`, `--train`, `--inference`, `--replay`, `--scan`, `--diagnose`) |
| `solo setup-usb` | USB permissions for LeRobot-compatible arms |
| `solo skills` | Deterministic skills: `list`, `show`, `call`, `plan`, `tools`, `serve`, `verify`, `router-config` |
| `solo serve` | Start a local model server (Ollama, vLLM, llama.cpp) |
| `solo ui` | Open Solo App (app.getsolo.tech) in the browser, connected to this machine |
| `solo swarm` | Share the served model with the solo-swarm network: `install`, `join`, `leave`, `status`, `wallet`, `network`, `leaderboard`, `privacy`, `connect`, `chat` |
| `solo status` | System and server status, or a model's training status on Solo Hub |
| `solo list` | Downloaded models in the Hugging Face cache and Ollama |
| `solo test` | Inference test against the running server |
| `solo stop` | Stop Solo services |
| `solo login` / `logout` / `whoami` | Solo Hub authentication and account info |
| `solo download` | Download a model from Solo Hub |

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

`solo serve` also needs [Docker](https://docs.docker.com/get-docker/).

<details>
<summary><b>Configuration</b>: <code>~/.solo/config.json</code></summary>

`solo setup` writes this file; defaults live in `solo/config/config.yaml`.

```json
{
    "hardware": {
        "use_gpu": false,
        "cpu_model": "Apple M3",
        "cpu_cores": 8,
        "memory_gb": 16.0,
        "gpu_vendor": "None",
        "gpu_model": "None",
        "gpu_memory": 0,
        "compute_backend": "CPU",
        "os": "Darwin"
    },
    "user": {
        "domain": "Software",
        "role": "Full-Stack Developer"
    },
    "server": {
        "type": "ollama",
        "ollama": {
            "default_port": 5070
        }
    },
    "active_model": {
        "server": "ollama",
        "name": "llama3.2:1b",
        "full_model_name": "llama3.2:1b",
        "port": 5070,
        "last_used": "2025-10-09 11:30:06"
    }
}
```

## Contributing

</details>

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/name`)
3. Commit your changes (`git commit -m 'Add feature'`)
4. Push the branch (`git push origin feature/name`)
5. Open a pull request

Questions and demos are welcome on [Discord](https://discord.gg/8kR5VvATUq).

## License

Apache 2.0. See [LICENSE](LICENSE).

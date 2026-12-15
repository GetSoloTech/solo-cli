# Two arms, one policy: bimanual YAM with PI0.5 or GR00T

Bring up I2RT YAM arms on CAN, teleoperate both with leader arms, record 14-D bimanual demonstrations and fine-tune a VLA foundation model.

**Level:** advanced · **Time:** ~240 min · **Robots:** yam · **Models:** pi05, groot

```bash
solo workshops get yam-bimanual-vla      # copy this module into ./yam-bimanual-vla
solo workshops run yam-bimanual-vla      # walk through every step
```

## Before you start

- Two YAM follower arms and two YAM leader arms with teaching handles
- Four CAN adapters (can0-can3)
- Linux
- A 24 GB+ NVIDIA GPU for PI0.5 / GR00T fine-tuning

## Why bimanual

Folding, handing over, holding while screwing: many tasks need two hands. A bimanual policy predicts both arms
together (14 values per step), so the arms coordinate instead of taking turns.

## Why a foundation model

PI0.5 and GR00T N1.5 are pretrained on many robots and tasks. Fine-tuning adapts them to your arms and your task
with far fewer demonstrations than training from scratch, and they follow the task text you record with.

| | PI0.5 | GR00T N1.5 |
| --- | --- | --- |
| From | Physical Intelligence (openpi, via LeRobot) | NVIDIA Isaac GR00T |
| Base weights | `lerobot/pi05_base` | `nvidia/GR00T-N1.5-3B` |
| GPU | 24 GB+ | 24 GB+ |

## CAN, not USB

YAM arms use CAN bus: one adapter per arm, 1 Mbit/s. There's no port scan or motor-ID step, and no calibration,
because the encoders are absolute.

## Safety

- `max_relative_target = 0.2` rad clips any per-step joint jump.
- Grippers are clamped to 0 (closed) - 1 (open).
- Keep the e-stop in reach in step 7, and start with slow tasks.

## Steps

### 1. Install the YAM SDK

Installs the I2RT SDK as solo-cli's `yam` extra.

Script: [`scripts/01_install_sdk.sh`](scripts/01_install_sdk.sh)

### 2. Bring up CAN

Brings up the four CAN interfaces at 1 Mbit/s. Needs sudo. Use I2RT's devices/install_devices.sh instead for stable names across reboots.

Script: [`scripts/02_can_up.sh`](scripts/02_can_up.sh)

### 3. Register the arms

Choose 'Bimanual YAM' and enter each arm's CAN interface. YAM motors have absolute encoders and fixed IDs, so there's no ID or calibration step.

Script: [`scripts/03_register_arms.sh`](scripts/03_register_arms.sh)

### 4. Teleoperate both arms

The leaders drive the followers; each handle's trigger drives its gripper. Joint jumps larger than 0.2 rad per step are clipped.

Script: [`scripts/04_teleop.sh`](scripts/04_teleop.sh)

### 5. Record bimanual demonstrations

Each frame stores 14 action values: six joints and a gripper per arm. Record 50+ episodes of a two-handed task.

Script: [`scripts/05_record.sh`](scripts/05_record.sh)

### 6. Fine-tune a VLA

Choose PI0.5 (option 6) or GR00T N1.5 (option 7). Both start from pretrained weights, so a few thousand steps can be enough.

Script: [`scripts/06_train_vla.sh`](scripts/06_train_vla.sh)

### 7. Deploy

Runs the fine-tuned policy on both arms. Stand by the e-stop.

Script: [`scripts/07_inference.sh`](scripts/07_inference.sh)

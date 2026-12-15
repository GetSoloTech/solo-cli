# Your first robot arm: SO-101 from box to teleop

Wire up an SO-101 leader/follower pair, set motor IDs, calibrate both arms and drive the follower by hand.

**Level:** beginner · **Time:** ~90 min · **Robots:** so101

```bash
solo workshops get so101-first-arm      # copy this module into ./so101-first-arm
solo workshops run so101-first-arm      # walk through every step
```

## Before you start

- An assembled SO-101 leader and follower arm, each on its own USB serial adapter
- Two 5 V / 12 V power supplies as specified for your kit
- Linux or macOS with Python 3.10+

## What you will build

A leader arm you move by hand and a follower arm that copies it in real time. This is teleoperation, and it is how
you will later show the robot a task so that a policy can learn it.

## How the pieces fit

| Part | Role |
| --- | --- |
| Leader arm | A passive arm you move. Its motors only read positions. |
| Follower arm | The arm that does the work. Its motors are position-controlled. |
| `solo robo` | Finds the ports, sets motor IDs, calibrates and runs the teleop loop (built on LeRobot). |
| `~/.solo/config.json` | Remembers ports, arm IDs and calibration, so later steps don't ask again. |

## Why each step exists

1. **Serial permissions.** The arms are USB serial devices; without access to `/dev/ttyACM*` every later step fails
   with a permission error.
2. **Scan.** Two arms look identical to the computer. The scan ties each one to its port.
3. **Motor IDs.** New Feetech motors all ship with ID 1. The bus needs IDs 1-6 to address each joint.
4. **Calibration.** Encoders read raw ticks. Calibration records each joint's middle and range so that "elbow at 90°"
   means the same thing on both arms.
5. **Teleop.** A loop reads the leader's joints and sends them as targets to the follower, many times a second.

## Safety

- Keep hands out of the follower's reach while teleop runs. Ctrl+C stops the loop.
- If a joint buzzes or gets hot, stop and recheck calibration for that joint.
- `solo skills call workspace_check` and `velocity_limit` (robot-safety pack) are the same checks a planner uses
  before it sends a motion.

## Next

Record demonstrations and train your first policy in `so101-imitation-learning`.

## Steps

### 1. Check your setup

Confirms solo-cli can reach Solo Hub and shows what the Hub knows about the SO-101.

Script: [`scripts/01_check_setup.sh`](scripts/01_check_setup.sh)

### 2. Serial-port permissions

Installs udev rules and adds you to the dialout group on Linux; on macOS it lists the connected adapters. Log out and back in if it adds you to a group.

Script: [`scripts/02_setup_usb.sh`](scripts/02_setup_usb.sh)

### 3. Find the arms

Plug in one arm at a time. The scan reports which serial port each arm is on and which motors answer.

Script: [`scripts/03_scan_ports.sh`](scripts/03_scan_ports.sh)

### 4. Set motor IDs

Each motor gets its ID (1-6) and baud rate. Connect motors one at a time when prompted; this is done once per arm.

Script: [`scripts/04_motor_ids.sh`](scripts/04_motor_ids.sh)

### 5. Calibrate both arms

Move each joint through its range when asked. Calibration maps encoder ticks to the same joint angles on both arms.

Script: [`scripts/05_calibrate.sh`](scripts/05_calibrate.sh)

### 6. Teleoperate

Move the leader; the follower copies it. Press Ctrl+C to stop. Keep the follower's workspace clear.

Script: [`scripts/06_teleop.sh`](scripts/06_teleop.sh)

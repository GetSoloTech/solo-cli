# Teach by showing: record, train and deploy a policy on SO-101

Record teleop demonstrations as a LeRobot dataset, train SmolVLA or ACT on them, and run the trained policy on the arm.

**Level:** intermediate · **Time:** ~180 min · **Robots:** so101 · **Models:** smolvla, act

```bash
solo workshops get so101-imitation-learning      # copy this module into ./so101-imitation-learning
solo workshops run so101-imitation-learning      # walk through every step
```

## Before you start

- Finished so101-first-arm (calibrated arms, working teleop)
- One or two USB cameras
- A HuggingFace account (`solo setup` saves the token)
- An NVIDIA GPU for training, or a cloud GPU

## The idea: imitation learning

You show the task; a neural policy learns to map what the cameras see and where the joints are to the next joint
targets. Teleop gives you the demonstrations for free: every frame stores camera images, the follower's joint state
and the leader's command (the action).

## SmolVLA or ACT?

| | SmolVLA | ACT |
| --- | --- | --- |
| What it is | A small vision-language-action model, pretrained on community robot data | Action Chunking Transformer, trained from scratch |
| Uses the task text | Yes | No |
| Episodes to start | ~50 | ~50 |
| GPU | 8+ GB for fine-tuning | 8+ GB; trains faster |
| Pick it when | you want one policy for several phrased tasks | you want a fast, reliable single task |

## Getting good data

- Same camera positions in recording and in deployment. Move a camera, and retrain.
- Smooth, purposeful motions. Hesitations become part of the policy.
- Vary where the object starts, within the area you'll deploy in.
- Replay a few episodes (step 2) before training; a broken dataset is the most common cause of a bad policy.

## Reading the training run

Loss should fall quickly and then flatten. Checkpoints land in `outputs/train/<dataset>_<policy>/`. Evaluate the
last checkpoint first, then an earlier one if the arm looks over-confident.

## Next

Combine the policy with deterministic skills and an LLM planner in `skills-and-router`.

## Steps

### 1. Record demonstrations

Pick a short task (e.g. 'put the cube in the bowl'). Record 20-50 episodes, resetting the scene between them. Vary the object's start position a little each time.

Script: [`scripts/01_record.sh`](scripts/01_record.sh)

### 2. Replay an episode

Plays a recorded episode back on the follower, which checks that the dataset holds what you meant to record. Set DATASET to the repo id you used while recording.

Script: [`scripts/02_replay.sh`](scripts/02_replay.sh)

### 3. Train a policy

Choose SmolVLA (option 1) to fine-tune a small vision-language-action model, or ACT (option 2) for a fast policy trained from scratch. 20k steps is a good first run.

Script: [`scripts/03_train.sh`](scripts/03_train.sh)

### 4. Run it on the robot

Loads your checkpoint and lets the policy drive the follower. Start with the object where it was during recording.

Script: [`scripts/04_inference.sh`](scripts/04_inference.sh)

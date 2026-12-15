#!/usr/bin/env bash
# Replay an episode
# Part of the Solo workshop "so101-imitation-learning". Run it with `solo workshops run so101-imitation-learning --step 2`.
set -euo pipefail

: "${DATASET:?set DATASET to the dataset repo id you recorded, e.g. DATASET=you/cube-in-bowl}"
solo robo --replay --dataset "$DATASET" --episode "${EPISODE:-0}"

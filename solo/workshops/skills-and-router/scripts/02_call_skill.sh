#!/usr/bin/env bash
# Call a skill
# Part of the Solo workshop "skills-and-router". Run it with `solo workshops run skills-and-router --step 2`.
set -euo pipefail

solo skills call so101_inverse_kinematics '{"tip": [0.2, 0.0, 0.05]}'
solo skills verify

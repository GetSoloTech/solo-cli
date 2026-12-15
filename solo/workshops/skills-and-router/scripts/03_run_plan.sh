#!/usr/bin/env bash
# Execute a plan
# Part of the Solo workshop "skills-and-router". Run it with `solo workshops run skills-and-router --step 3`.
set -euo pipefail

solo skills plan 'move_above(red_cube)
grasp(red_cube)
lift()
move_above(bowl)
release(bowl)' \
  --objects '{"red_cube": [0.2, 0.05, 0.0125], "bowl": [0.15, -0.12, 0.03]}'

#!/usr/bin/env bash
# Calibrate both arms
# Part of the Solo workshop "so101-first-arm". Run it with `solo workshops run so101-first-arm --step 5`.
set -euo pipefail

solo robo --calibrate all

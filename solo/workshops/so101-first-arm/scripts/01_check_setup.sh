#!/usr/bin/env bash
# Check your setup
# Part of the Solo workshop "so101-first-arm". Run it with `solo workshops run so101-first-arm --step 1`.
set -euo pipefail

solo whoami || solo login
solo robots show so101

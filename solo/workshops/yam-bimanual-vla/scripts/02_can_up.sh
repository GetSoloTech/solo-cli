#!/usr/bin/env bash
# Bring up CAN
# Part of the Solo workshop "yam-bimanual-vla". Run it with `solo workshops run yam-bimanual-vla --step 2`.
set -euo pipefail

for dev in can0 can1 can2 can3; do
  sudo ip link set "$dev" up type can bitrate 1000000 || echo "skip $dev"
done
ip -brief link | grep can || true

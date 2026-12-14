#!/usr/bin/env bash
set -euo pipefail
image=${1:?image required}
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
network="ha-replay-$(cat /proc/sys/kernel/random/uuid)"
docker network create --internal "$network" >/dev/null
trap 'docker network rm "$network" >/dev/null' EXIT

docker run --rm --network "$network" \
  --mount "type=bind,source=$root/validate_homeassistant.py,target=/tmp/validate_homeassistant.py,readonly" \
  --entrypoint python3 "$image" /tmp/validate_homeassistant.py

#!/usr/bin/env bash
set -euo pipefail
docker image inspect "${1:?image required}" | jq -e '.[0].Config | .User == "65532:65532" and .Entrypoint == ["/manager"] and (.ExposedPorts | has("9090/tcp"))'

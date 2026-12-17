#!/usr/bin/env bash
set -euo pipefail

compose_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
docker compose --project-directory "$compose_dir" --env-file "$compose_dir/.env" -f "$compose_dir/compose.yml" down

#!/usr/bin/env bash
set -euo pipefail

compose_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
env_file="$compose_dir/.env"

if [[ ! -f "$env_file" ]]; then
  umask 077
  cat > "$env_file" <<EOF
INFLUXDB_ADMIN_USER=admin
INFLUXDB_ADMIN_PASSWORD=$(openssl rand -hex 24)
INFLUXDB_ADMIN_TOKEN=$(openssl rand -hex 32)
INFLUXDB_ORG=monitoring
INFLUXDB_BUCKET=metrics
GRAFANA_ADMIN_PASSWORD=$(openssl rand -hex 24)
N8N_NETWORK=day65-n8n_default
EOF
  echo "Created $env_file with random credentials."
fi

set -a
# shellcheck disable=SC1090
source "$env_file"
set +a

docker network inspect "${N8N_NETWORK:-day65-n8n_default}" >/dev/null
docker compose --project-directory "$compose_dir" --env-file "$env_file" -f "$compose_dir/compose.yml" config --quiet
docker compose --project-directory "$compose_dir" --env-file "$env_file" -f "$compose_dir/compose.yml" up -d --remove-orphans
docker compose --project-directory "$compose_dir" --env-file "$env_file" -f "$compose_dir/compose.yml" ps
echo "Grafana: http://127.0.0.1:3000 (admin password: $env_file)"

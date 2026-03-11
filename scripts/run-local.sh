#!/usr/bin/env bash
set -euo pipefail

cp -n .env.example .env || true

docker compose up -d --build

echo "PerfScope is starting."
echo "- App: http://localhost"
echo "- API health: http://localhost/api/health"
echo "- Prometheus: http://localhost:9090"
echo "- Grafana: http://localhost:3001"

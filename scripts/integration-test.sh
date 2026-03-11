#!/usr/bin/env bash
set -euo pipefail

if ! command -v docker >/dev/null 2>&1; then
  echo "docker is required"
  exit 1
fi

cp -n .env.example .env || true

docker compose up -d --build postgres redis api worker

cleanup() {
  docker compose down -v
}
trap cleanup EXIT

echo "Waiting for API health endpoint..."
for _ in $(seq 1 60); do
  if curl -fsS http://localhost:8000/api/health >/dev/null 2>&1; then
    break
  fi
  sleep 2
done

payload='{"url":"https://example.com"}'
create_response=$(curl -fsS -X POST http://localhost:8000/api/checks -H 'Content-Type: application/json' -d "$payload")
check_id=$(python3 -c 'import json,sys;print(json.loads(sys.stdin.read())["id"])' <<<"$create_response")

echo "Submitted check: $check_id"

for _ in $(seq 1 90); do
  details=$(curl -fsS "http://localhost:8000/api/checks/$check_id")
  status=$(python3 -c 'import json,sys;print(json.loads(sys.stdin.read())["status"])' <<<"$details")

  if [[ "$status" == "done" ]]; then
    code=$(python3 -c 'import json,sys;print(json.loads(sys.stdin.read())["result"]["status_code"])' <<<"$details")
    echo "Check completed with status code: $code"
    exit 0
  fi

  if [[ "$status" == "failed" ]]; then
    msg=$(python3 -c 'import json,sys;print(json.loads(sys.stdin.read()).get("error_message"))' <<<"$details")
    echo "Check failed: $msg"
    exit 1
  fi

  sleep 2
done

echo "Timed out waiting for check completion"
exit 1

#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."

PORT=5000

python3 environment/game_api.py &
SERVER_PID=$!

cleanup() {
  kill "$SERVER_PID" >/dev/null 2>&1 || true
  wait "$SERVER_PID" 2>/dev/null || true
}
trap cleanup EXIT

echo "Waiting for game API to become ready..."
for _ in $(seq 1 30); do
  if curl -s "http://127.0.0.1:${PORT}/rooms" >/dev/null 2>&1; then
    echo "API is ready."
    break
  fi
  sleep 0.5
done

python3 -m pytest tests/test_outputs.py -v

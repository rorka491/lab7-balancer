#!/usr/bin/env bash
set -euo pipefail
BALANCER_URL="${BALANCER_URL:-http://localhost:8080}"

echo "== GET /process x 9 через $BALANCER_URL =="
for i in $(seq 1 9); do
  resp=$(curl -s "$BALANCER_URL/process")
  echo "запрос $i -> $resp"
done

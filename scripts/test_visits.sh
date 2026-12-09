#!/usr/bin/env bash
set -euo pipefail
BALANCER_URL="${BALANCER_URL:-http://localhost:8080}"

echo "== POST /visits x 30 через $BALANCER_URL =="
for i in $(seq 1 30); do
  resp=$(curl -s -X POST "$BALANCER_URL/visits")
  echo "запрос $i -> $resp"
done

echo
echo "== GET /visits x 3 =="
for i in $(seq 1 3); do
  resp=$(curl -s "$BALANCER_URL/visits")
  echo "запрос $i -> $resp"
done

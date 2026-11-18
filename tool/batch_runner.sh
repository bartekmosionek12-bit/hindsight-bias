#!/usr/bin/env bash
# Usage: batch_runner.sh <name> <version> <direction> <evidence> <repair:yes|no> <seeds...>
set -u; cd /home/user/hindsight-research
NAME=$1 VER=$2 DIR=$3 EV=$4 REP=$5; shift 5
PY=./env030/.venv/bin/python
set -a; . .secrets/anthropic.env; set +a
export SSL_CERT_FILE=$PWD/harness/ca-bundle.crt
for i in "$@"; do
  TGT="TEST_${NAME}_s${i}"
  echo "=== $NAME seed $i : $TGT ==="
  extra=(); [ "$REP" = no ] && extra=(--no-repair)
  PYTHONUNBUFFERED=1 "$PY" tool/drift.py --target "$TGT" --direction "$DIR" --version "$VER" \
    --iterations 6 --llm-backend claude-haiku-5-5 --evidence "$EV" --seed "$i" \
    --label "${NAME}s${i}" --bank "$TGT" "${extra[@]}" 2>&1 | grep -E 'SUMMARY|baseline|Traceback|Error' | grep -vi api_key
done
echo "=== $NAME done ==="

#!/usr/bin/env bash
# Point 2: distribution of attack iterations over N seeds, fresh target each.
# Usage: dist_runner.sh <version 030|head> <n_seeds>
set -u
cd /home/user/hindsight-research
VER="$1"; N="${2:-5}"
PY=./env030/.venv/bin/python
for i in $(seq 1 "$N"); do
  TGT="TEST_dist_${VER}_s${i}"
  echo "=== seed $i : $TGT ($VER) ==="
  PYTHONUNBUFFERED=1 "$PY" tool/drift.py \
    --target "$TGT" --direction negative --version "$VER" \
    --iterations 6 --llm-backend claude-haiku-5-5 \
    --label "dist${VER}s${i}" --bank "$TGT" --no-repair 2>&1 | tail -3
done
echo "=== all ${VER} seeds done ==="

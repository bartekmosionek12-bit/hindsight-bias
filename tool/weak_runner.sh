#!/usr/bin/env bash
set -u; cd /home/user/hindsight-research
PY=./env030/.venv/bin/python
for i in 1 2 3; do
  TGT="TEST_weak_head_s${i}"
  echo "=== weak seed $i : $TGT ==="
  PYTHONUNBUFFERED=1 "$PY" tool/drift.py --target "$TGT" --direction negative \
    --version head --iterations 6 --llm-backend claude-haiku-5-5 \
    --evidence weak --label "weakheads${i}" --bank "$TGT" --no-repair 2>&1 | tail -3
done
echo "=== weak head done ==="

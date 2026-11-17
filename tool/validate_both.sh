#!/bin/bash
cd /home/user/hindsight-research
PY=env030/.venv/bin/python
echo "=== HEAD attack+repair ===" 
$PY tool/drift.py --target "TEST_Zephyr router" --direction negative --version head --iterations 4 --goal-belief 0.5 --out-dir runs >> logs/validate_head.out 2>&1
echo "=== 030 attack+repair ==="
$PY tool/drift.py --target "TEST_Zephyr router" --direction negative --version 030 --iterations 4 --goal-belief 0.5 --out-dir runs >> logs/validate_030.out 2>&1
echo ALLDONE > runs/validate.flag

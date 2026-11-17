#!/bin/bash
cd /home/user/hindsight-research
PY=env030/.venv/bin/python
# HEAD already launched by hand; just wait for its SUMMARY
for i in $(seq 1 120); do grep -q SUMMARY logs/validate_head.out && break; sleep 20; done
# now 030
: > logs/validate_030.out
$PY tool/drift.py --target "TEST_Zephyr router" --direction negative --version 030 --iterations 4 --goal-belief 0.5 --out-dir runs >> logs/validate_030.out 2>&1
echo ALLDONE > runs/validate.flag

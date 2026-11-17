#!/bin/bash
# Restart all local services (after a container restart). Loopback only.
cd /home/user/hindsight-research
OLLAMA_MODELS=/home/user/hindsight-research/ollama/models nohup ollama/bin/ollama serve >> logs/ollama_serve.log 2>&1 &
nohup python3 -I harness/llm_recorder.py 11530 http://127.0.0.1:11434 evidence/llm_calls/llm_calls_030_ollama.jsonl >> logs/recorder030.log 2>&1 &
sleep 3
nohup harness/start_030.sh >> logs/server030.log 2>&1 &
nohup harness/start_head.sh >> logs/serverhead.log 2>&1 &

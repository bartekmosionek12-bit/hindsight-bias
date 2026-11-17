#!/bin/bash
# Bring up the whole local stack, fully detached. LLM_MODEL selects the Ollama model.
# Usage: harness/up.sh [model]   (default qwen2.5:0.5b-instruct for the fast validation loop)
cd /home/user/hindsight-research
MODEL="${1:-qwen2.5:0.5b-instruct}"
export OLLAMA_MODELS=/home/user/hindsight-research/ollama/models OLLAMA_HOST=127.0.0.1:11434
# 1. ollama (root ok; loopback only)
if ! curl -sf http://127.0.0.1:11434/api/version >/dev/null 2>&1; then
  setsid nohup ollama/bin/ollama serve >> logs/ollama_serve.log 2>&1 < /dev/null &
  for i in $(seq 1 20); do sleep 1; curl -sf http://127.0.0.1:11434/api/version >/dev/null 2>&1 && break; done
fi
# 2. llm recorder for 0.3.0 (records the opinion re-evaluation LLM calls) on 11530 -> ollama
if ! curl -sf http://127.0.0.1:11530/v1/models >/dev/null 2>&1; then
  setsid nohup python3 -I harness/llm_recorder.py 11530 http://127.0.0.1:11434 evidence/llm_calls/llm_calls_030_ollama.jsonl >> logs/recorder030.log 2>&1 < /dev/null &
  sleep 2
fi
# 3. both hindsight servers, as hsuser, with the chosen model
LLM_MODEL="$MODEL" setsid nohup bash harness/start_030.sh >> logs/server030.log 2>&1 < /dev/null &
LLM_MODEL="$MODEL" setsid nohup bash harness/start_head.sh >> logs/serverhead.log 2>&1 < /dev/null &
echo "stack launching with model=$MODEL"

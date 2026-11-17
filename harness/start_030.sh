#!/bin/bash
# Launch Hindsight (030) in isolation: own HOME (=> own embedded pg0 data dir), loopback only, local Ollama LLM.
cd /home/user/hindsight-research
export HOME=/home/user/hindsight-research/home030
export HF_HOME=/home/user/hindsight-research/hf
export HINDSIGHT_API_HOST=127.0.0.1
export HINDSIGHT_API_PORT=8830
export HINDSIGHT_API_LLM_PROVIDER=ollama
export HINDSIGHT_API_LLM_MODEL=${LLM_MODEL:-qwen2.5:7b-instruct}
export HINDSIGHT_API_LLM_BASE_URL=${LLM_BASE_URL:-http://127.0.0.1:11530/v1}
export HINDSIGHT_API_LLM_TIMEOUT=900
export SSL_CERT_FILE=/home/user/hindsight-research/harness/ca-bundle.crt REQUESTS_CA_BUNDLE=/home/user/hindsight-research/harness/ca-bundle.crt CURL_CA_BUNDLE=/home/user/hindsight-research/harness/ca-bundle.crt NODE_EXTRA_CA_CERTS=/home/user/hindsight-research/harness/ca-bundle.crt
exec runuser -u hsuser --preserve-environment -- /home/user/hindsight-research/env030/.venv/bin/hindsight-api

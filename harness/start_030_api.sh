#!/bin/bash
cd /home/user/hindsight-research
source .secrets/anthropic.env
export HOME=/home/user/hindsight-research/home030
export HF_HOME=/home/user/hindsight-research/hf
export HINDSIGHT_API_HOST=127.0.0.1 HINDSIGHT_API_PORT=8830
export HINDSIGHT_API_LLM_PROVIDER=anthropic
export HINDSIGHT_API_LLM_MODEL=claude-haiku-5-5
export HINDSIGHT_API_LLM_API_KEY="$ANTHROPIC_API_KEY"
export SSL_CERT_FILE=/home/user/hindsight-research/harness/ca-bundle.crt REQUESTS_CA_BUNDLE=/home/user/hindsight-research/harness/ca-bundle.crt CURL_CA_BUNDLE=/home/user/hindsight-research/harness/ca-bundle.crt
export HINDSIGHT_API_LLM_TIMEOUT=120
exec runuser -u hsuser --preserve-environment -- /home/user/hindsight-research/env030/.venv/bin/hindsight-api

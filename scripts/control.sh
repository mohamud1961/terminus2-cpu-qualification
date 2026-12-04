#!/usr/bin/env bash
set -euo pipefail
mkdir -p logs
task_path="${TASK_PATH:-task-portable}"
extra=()
if [[ "${CAPTURE_TASK_IMAGE:-0}" == 1 ]]; then extra+=(--environment-kwarg keep_containers=true); fi
export OPENAI_API_KEY=local-placeholder LITELLM_LOCAL_MODEL_COST_MAP=True LITELLM_TELEMETRY=False
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY=127.0.0.1,localhost
.harbor/bin/harbor trials start -p "$task_path" -a nop --env docker --no-delete "${extra[@]}" --trials-dir logs/portable-nop
python scripts/check-result.py nop
.harbor/bin/harbor trials start -p "$task_path" -a oracle --env docker --no-delete "${extra[@]}" --trials-dir logs/portable-oracle
python scripts/check-result.py oracle

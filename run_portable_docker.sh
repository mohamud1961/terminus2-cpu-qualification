#!/bin/bash
# On a Docker-capable Linux CPU host. Read docs before use; no paid provider or remote endpoint.
set -euo pipefail
cd "$(dirname "$0")"
command -v docker >/dev/null || { echo "Docker executable missing" >&2; exit 69; }
docker info --format '{{.ServerVersion}}' >/dev/null || { echo "Docker daemon unavailable" >&2; exit 69; }
harbor="${HARBOR_PY_ENV:-.harbor}/bin/harbor"
[[ "$("$harbor" --version)" = 0.28.0 ]] || { echo "Harbor 0.28.0 required" >&2; exit 65; }
export OPENAI_API_KEY=local-placeholder LITELLM_LOCAL_MODEL_COST_MAP=True LITELLM_TELEMETRY=False
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY=127.0.0.1,localhost
task_path="${TASK_PATH:-task-portable}"
extra=()
if [[ "${CAPTURE_TASK_IMAGE:-0}" == 1 ]]; then extra+=(--no-delete --environment-kwarg keep_containers=true); fi
agent_timeout=()
case "${AGENT_TIMEOUT_MULTIPLIER:-1}" in
  1) ;;
  4) agent_timeout+=(--agent-timeout-multiplier 4) ;;
  *) echo "Unsupported agent timeout multiplier" >&2; exit 2 ;;
esac
weights="${1:?Pass the local TMax checkpoint directory}"
python="${MODEL_PYTHON:?Set MODEL_PYTHON to the CPU torch/transformers Python path}"
mkdir -p logs
if [ ! -d logs/portable-oracle ]; then
 "$harbor" trials start -p "$task_path" -a oracle --env docker "${extra[@]}" --trials-dir logs/portable-oracle
fi
python3 - <<'PY'
from pathlib import Path
import json
p=list(Path('logs/portable-oracle').glob('*/result.json'))
assert len(p)==1
r=json.loads(p[0].read_text())
assert not r.get('exception_info') and r['verifier_result']['rewards']['reward']==1, r.get('exception_info')
assert (p[0].parent/'verifier/observed-sorted.txt').read_bytes()==b'apple\npear\nplum\n'
PY
"$python" serve_cpu.py --model-path "$weights" --model-id tmax-local --port 18796 --log logs/portable-model.jsonl >logs/portable-endpoint.log 2>&1 &
pid=$!; trap 'kill "$pid" 2>/dev/null || true' EXIT
for i in $(seq 1 45); do
 if curl --noproxy '*' -fsS http://127.0.0.1:18796/health >logs/portable-health.json 2>/dev/null; then break; fi
 if ! kill -0 "$pid" 2>/dev/null; then cat logs/portable-endpoint.log; exit 1; fi
 sleep 1
done
test -s logs/portable-health.json
"$harbor" trials start -p "$task_path" -a terminus-2 --env docker "${extra[@]}" "${agent_timeout[@]}" -m openai/tmax-local --base-url http://127.0.0.1:18796/v1 \
 --agent-kwarg 'temperature=0' --agent-kwarg 'max_turns=4' --agent-kwarg 'proactive_summarization_threshold=1024' \
 --agent-kwarg 'model_info={"max_input_tokens":8192,"max_output_tokens":384,"input_cost_per_token":0,"output_cost_per_token":0}' \
 --trials-dir logs/portable-tmax

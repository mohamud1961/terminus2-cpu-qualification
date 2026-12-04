#!/usr/bin/env bash
set -euo pipefail
mkdir -p logs
export OPENAI_API_KEY=local-placeholder LITELLM_LOCAL_MODEL_COST_MAP=True LITELLM_TELEMETRY=False
unset HTTP_PROXY HTTPS_PROXY ALL_PROXY http_proxy https_proxy all_proxy
export NO_PROXY=127.0.0.1,localhost
.model/bin/python serve_cpu.py --model-path "$PWD/.models/tmax" --model-id tmax-local --port 18796 --log logs/warm-model.jsonl >logs/warm-endpoint.log 2>&1 &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT
for i in $(seq 1 60); do
  if curl --noproxy '*' -fsS --max-time 2 http://127.0.0.1:18796/health >logs/warm-health.json 2>/dev/null; then break; fi
  if ! kill -0 "$pid" 2>/dev/null; then cat logs/warm-endpoint.log; exit 1; fi
  sleep 1
done
test -s logs/warm-health.json
python scripts/warm-component-pair.py
wait_for_idle() {
  for i in $(seq 1 72); do
    if curl --noproxy '*' -fsS --max-time 3 http://127.0.0.1:18796/health >/dev/null 2>&1; then return 0; fi
    if ! kill -0 "$pid" 2>/dev/null; then return 1; fi
    sleep 5
  done
  return 1
}
printf 'trial\tendpoint_lines_before\tendpoint_lines_after\tharbor_exit\n' > logs/warm-pair-boundaries.tsv
for trial in 1 2; do
  before=$(wc -l < logs/warm-model.jsonl | tr -d ' ')
  set +e
  .harbor/bin/harbor trials start -p task-portable-snapshot -a terminus-2 --env docker --no-delete --environment-kwarg keep_containers=true \
    -m openai/tmax-local --base-url http://127.0.0.1:18796/v1 \
    --agent-kwarg 'temperature=0' --agent-kwarg 'max_turns=4' --agent-kwarg 'proactive_summarization_threshold=1024' \
    --agent-kwarg 'model_info={"max_input_tokens":8192,"max_output_tokens":384,"input_cost_per_token":0,"output_cost_per_token":0}' \
    --trials-dir "logs/warm-$trial"
  status=$?
  set -e
  if ! wait_for_idle; then echo 'Endpoint did not become idle after trial' >&2; exit 1; fi
  after=$(wc -l < logs/warm-model.jsonl | tr -d ' ')
  printf '%s\t%s\t%s\t%s\n' "$trial" "$before" "$after" "$status" >> logs/warm-pair-boundaries.tsv
done
python scripts/summarize-warm-pair.py

#!/usr/bin/env python3
"""Check actual Harbor results, verifier bytes and, for the model, native ATIF actions."""
import json
from pathlib import Path
import sys

kind = sys.argv[1]
if kind not in ('nop', 'oracle', 'tmax'):
    raise SystemExit('unsupported kind')
paths = list(Path(f'logs/portable-{kind}').glob('*/result.json'))
if len(paths) != 1:
    raise SystemExit(f'Expected one {kind} result; found {len(paths)}')
result_path = paths[0]
result = json.loads(result_path.read_text())
if result.get('exception_info'):
    raise SystemExit(f'{kind} trial exception: {result["exception_info"]}')
verifier = result.get('verifier_result') or {}
reward = (verifier.get('rewards') or {}).get('reward')
expected_reward = 0 if kind == 'nop' else 1
if reward != expected_reward:
    raise SystemExit(f'{kind} reward was {reward!r}, expected {expected_reward}')
if kind != 'nop':
    observed = result_path.parent / 'verifier/observed-sorted.txt'
    if not observed.is_file() or observed.read_bytes() != b'apple\npear\nplum\n':
        raise SystemExit(f'{kind} observed output bytes do not match')
if kind == 'tmax':
    trajectory = result_path.parent / 'agent/trajectory.json'
    if not trajectory.is_file():
        raise SystemExit('Missing native Terminus-2 trajectory')
    trace = json.loads(trajectory.read_text())
    steps = [step for step in trace.get('steps', [])
             if any(call.get('function_name') == 'bash_command' for call in (step.get('tool_calls') or []))
             and ((step.get('observation') or {}).get('results') or [])]
    if not steps:
        raise SystemExit('No bash command with terminal observation in native trajectory')
    receipts = Path('logs/portable-model.jsonl')
    if not receipts.is_file():
        raise SystemExit('No model endpoint receipt')
    calls = [json.loads(line) for line in receipts.read_text().splitlines() if line.strip()]
    if not any(row.get('model') == 'tmax-local' and row.get('output_tokens', 0) > 0 for row in calls):
        raise SystemExit('No generated-token receipt from the public model')
    print(f'Native trajectory contains {len(steps)} bash step(s) with observations')
print(f'{kind}: independent reward={reward}, expected={expected_reward}, result={result_path}')

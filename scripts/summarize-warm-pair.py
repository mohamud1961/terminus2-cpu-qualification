#!/usr/bin/env python3
"""Record measured outcomes without treating a failed task as a passed task."""
from pathlib import Path
import json
root=Path('logs')
endpoint=[json.loads(x) for x in (root/'warm-model.jsonl').read_text().splitlines() if x.strip()]
boundaries=(root/'warm-pair-boundaries.tsv').read_text().splitlines()[1:]
rows=[]
for line in boundaries:
    trial,start,end,exit_code=map(int,line.split('\t'))
    matches=list((root/f'warm-{trial}').glob('*/result.json'))
    if len(matches)!=1:raise SystemExit(f'Trial {trial}: missing or ambiguous Harbor result')
    path=matches[0]; result=json.loads(path.read_text()); lock=json.loads((path.parent/'lock.json').read_text())
    responses=endpoint[start:end]
    rows.append({'trial':trial,'task_digest':lock['task']['digest'],'timeout_multiplier':lock['timeout_multiplier'],
                 'harbor_exit':exit_code,'reward':(result.get('verifier_result') or {}).get('rewards'),
                 'exception':(result.get('exception_info') or {}).get('exception_type'),
                 'responses':[{'seconds':r['seconds'],'input_tokens':r['input_tokens'],'output_tokens':r['output_tokens'],
                               'finish_reason':r['finish_reason'],'last_token_id':r.get('last_token_id')} for r in responses],
                 'result_path':str(path)})
if len(rows)!=2 or rows[0]['task_digest']!=rows[1]['task_digest']:
    raise SystemExit('Matched pair did not preserve one task digest')
if any(row['timeout_multiplier']!=1.0 for row in rows):raise SystemExit('Expected original task timeout')
Path('reports').mkdir(exist_ok=True)
Path('reports/warm-pair-summary.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))

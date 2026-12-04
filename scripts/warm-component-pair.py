#!/usr/bin/env python3
"""Time two identical real endpoint requests after an explicit short warmup."""
import json
from pathlib import Path
import time
import urllib.request

messages=json.loads(Path('diagnostics/first-native-prompt.json').read_text())['messages']
rows=[]
for name, cap in [('warmup',16),('same-prompt-1',192),('same-prompt-2',192)]:
    data=json.dumps({'model':'tmax-local','messages':messages,'temperature':0,'max_tokens':cap}).encode()
    request=urllib.request.Request('http://127.0.0.1:18796/v1/chat/completions',data=data,
                                   headers={'Content-Type':'application/json'})
    start=time.monotonic()
    try:
        with urllib.request.urlopen(request,timeout=360) as response:
            result=json.load(response)
        rows.append({'label':name,'http_status':200,'wall_seconds':round(time.monotonic()-start,4),
                     'finish_reason':result['choices'][0]['finish_reason'],'usage':result['usage']})
    except Exception as error:
        rows.append({'label':name,'error_type':type(error).__name__,'error':str(error),
                     'wall_seconds':round(time.monotonic()-start,4)})
        Path('logs/warm-components.json').write_text(json.dumps(rows,indent=2)+'\n')
        raise
    Path('logs/warm-components.json').write_text(json.dumps(rows,indent=2)+'\n')
print(json.dumps(rows,indent=2))

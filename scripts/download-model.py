#!/usr/bin/env python3
"""Download and check only the public, immutable checkpoint in the manifest."""
import hashlib
import json
from pathlib import Path
import subprocess

manifest = json.loads(Path('model-manifests/tmax.json').read_text())
assert manifest['repo'] == 'hamishivi/tmax-v1.1-2b'
assert manifest['revision'] == '6250a258a73f59298a0c9a28e8eeb07b7a673fca'
target = Path('.models/tmax')
target.mkdir(parents=True, exist_ok=True)
for name, expected in manifest['files'].items():
    if Path(name).name != name:
        raise SystemExit('Unexpected model filename')
    path = target / name
    url = f"https://huggingface.co/{manifest['repo']}/resolve/{manifest['revision']}/{name}"
    print(f'Downloading public model file {name}', flush=True)
    subprocess.run(['curl', '--fail', '--location', '--silent', '--show-error', '--retry', '3',
                    '--connect-timeout', '30', '--max-time', '1800', '--output', str(path), url], check=True)
    if path.stat().st_size != expected['bytes']:
        raise SystemExit(f'Unexpected size for {name}')
    with path.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    if digest != expected['sha256']:
        raise SystemExit(f'Unexpected hash for {name}')
    print(f'Verified {name}: {digest}', flush=True)

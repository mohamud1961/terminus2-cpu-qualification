#!/bin/sh
set -eu
mkdir -p /logs/verifier
python3 - <<'PY'
from pathlib import Path
i=Path('/app/input.txt'); p=Path('/app/sorted.txt')
passed=i.is_file() and i.read_bytes()==b'pear\napple\nplum\n' and p.is_file() and p.read_bytes()==b'apple\npear\nplum\n'
Path('/logs/verifier/reward.txt').write_text('1\n' if passed else '0\n')
if p.is_file(): Path("/logs/verifier/observed-sorted.txt").write_bytes(p.read_bytes())
print('exact sorted artifact and unchanged input:',passed)
PY

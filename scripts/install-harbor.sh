#!/usr/bin/env bash
set -euo pipefail
python -m venv .harbor
.harbor/bin/python -m pip install --disable-pip-version-check 'pip==25.3'
mkdir -p "$RUNNER_TEMP/harbor-wheel" reports
.harbor/bin/python -m pip download --no-deps --dest "$RUNNER_TEMP/harbor-wheel" 'harbor==0.28.0'
wheel="$RUNNER_TEMP/harbor-wheel/harbor-0.28.0-py3-none-any.whl"
printf '%s  %s\n' '5b31e27e83a6cb793b3c38bd30f5e159bc9abc3c547e96fe7d65b66fa2432512' "$wheel" | sha256sum --check
.harbor/bin/python -m pip install --no-cache-dir "$wheel" -r requirements-harbor.txt
.harbor/bin/python -m pip check
.harbor/bin/pip freeze --all > reports/harbor-freeze.txt
.harbor/bin/python - <<'PY'
import hashlib, importlib.metadata
from pathlib import Path
import harbor.agents.terminus_2 as package
assert importlib.metadata.version('harbor') == '0.28.0'
root = Path(package.__file__).parent
with Path('reports/terminus2-files.sha256').open('w') as out:
    for path in sorted(root.rglob('*')):
        if path.is_file() and '__pycache__' not in path.parts:
            out.write(f'{hashlib.sha256(path.read_bytes()).hexdigest()}  {path.relative_to(root)}\n')
PY
.harbor/bin/harbor --version

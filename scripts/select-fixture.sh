#!/usr/bin/env bash
set -euo pipefail
case "${FIXTURE:-original}" in
  original) task_path=task-portable; checksums=task-fixture.sha256 ;;
  snapshot) task_path=task-portable-snapshot; checksums=task-snapshot-fixture.sha256 ;;
  *) echo 'Unsupported fixture selection' >&2; exit 2 ;;
esac
mkdir -p reports
sha256sum -c "$checksums"
printf 'TASK_PATH=%s\n' "$task_path" >> "$GITHUB_ENV"
printf 'Selected fixture: %s\n' "$task_path" > reports/fixture.txt

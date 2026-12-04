#!/usr/bin/env bash
set -euo pipefail
mkdir -p reports
docker image ls --no-trunc > reports/docker-images.txt
[ -f reports/containers-before.txt ] || { echo 'Missing initial container inventory' >&2; exit 1; }
mapfile -t containers < <(comm -13 reports/containers-before.txt <(docker ps -aq --no-trunc | sort))
[ "${#containers[@]}" -gt 0 ] || { echo 'No retained task containers found' >&2; exit 1; }
docker inspect --format '{{.Id}} {{.Image}} {{.Name}}' "${containers[@]}" > reports/task-containers.txt
mapfile -t images < <(docker inspect --format '{{.Image}}' "${containers[@]}" | sort -u)
docker image inspect "${images[@]}" > reports/task-images.json
: > reports/task-packages.txt
for img in "${images[@]}"; do
  printf 'IMAGE %s\n' "$img" >> reports/task-packages.txt
  docker run --rm --entrypoint dpkg-query "$img" -W '-f=${Package}=${Version}\n' >> reports/task-packages.txt
done
docker rm "${containers[@]}" > reports/removed-task-containers.txt

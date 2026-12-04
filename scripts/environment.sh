#!/usr/bin/env bash
set -euo pipefail
mkdir -p reports
{
  uname -a
  getconf _NPROCESSORS_ONLN
  lscpu 2>/dev/null || true
  cat /proc/pressure/cpu 2>/dev/null || true
  uptime
  free -h
  df -h .
  cat /sys/fs/cgroup/memory.max 2>/dev/null || true
  cat /sys/fs/cgroup/cpu.max 2>/dev/null || true
  docker version
  git rev-parse HEAD
  python --version
} > reports/environment.txt 2>&1
cat reports/environment.txt

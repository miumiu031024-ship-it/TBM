#!/bin/bash
set -euo pipefail
n="$1";case "$n" in I01|I02) ;; *) exit 2;; esac
R=/workspace/scratch/tbm-structure-100-20261127
T=/tmp/tbm-inlet-cases-20261127/$n
c=$R/$n
test -d "$T/processor0/constant"
test ! -e "$c/log.simpleFoam-0-100"
printf '%s\n' "$n" > "$R/active-case.txt"
trap 'printf "%s\n" none > "$R/active-case.txt"' EXIT
date -u +%FT%TZ > "$c/solver-start-UTC.txt"
TIMEFORMAT='real_seconds %3R user_seconds %3U sys_seconds %3S'
{ time bash "$R/native_foam.sh" parallel simpleFoam -parallel -case "$T" > "$c/log.simpleFoam-0-100" 2>&1; } 2> "$c/solver-time.txt"
date -u +%FT%TZ > "$c/solver-end-UTC.txt"
grep -q '^Time = 100' "$c/log.simpleFoam-0-100"
grep -q '^End' "$c/log.simpleFoam-0-100"

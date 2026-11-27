#!/bin/bash
case_name="$1"
stage="$2"
set --
source /usr/lib/openfoam/openfoam2412/etc/bashrc
set -euo pipefail
case "$case_name" in I01|I02) ;; *) exit 2;; esac
root=/workspace/scratch/tbm-structure-100-20261127
cd "$root/$case_name"
if test "$stage" = prepare; then
 cp system/controlDict.binaryDecompose system/controlDict
 decomposePar -time 0 -force -noFunctionObjects > log.decomposePar 2>&1
elif test "$stage" = solve; then
 test ! -e log.simpleFoam-20-100
 cp system/controlDict.compressedOutput system/controlDict
 printf '%s\n' "$case_name" > "$root/active-case.txt"
 date -u +%FT%TZ > solver-start-UTC.txt
 TIMEFORMAT='real_seconds %3R user_seconds %3U sys_seconds %3S'
 { time mpirun --mca btl_vader_single_copy_mechanism none -np 4 simpleFoam -parallel > log.simpleFoam-20-100 2>&1; } 2> solver-time.txt
 date -u +%FT%TZ > solver-end-UTC.txt
 grep -q '^Time = 100' log.simpleFoam-20-100
 grep -q '^End' log.simpleFoam-20-100
 printf '%s\n' none > "$root/active-case.txt"
else exit 2; fi

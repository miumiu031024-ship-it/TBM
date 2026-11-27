#!/bin/bash
case_name="$1"
stage="$2"
set --
source /usr/lib/openfoam/openfoam2412/etc/bashrc
set -euo pipefail
case "$case_name" in B00|C01|C02) ;; *) exit 2;; esac
root=/workspace/scratch/tbm-structure-100-20261127
cd "$root/$case_name"
if test "$stage" = prepare; then
 date -u +%FT%TZ > run-start-UTC.txt
 if test ! -f baseline20-complete.txt; then
  simpleFoam -postProcess -time 20 > log.postProcess20 2>&1
  if test -d postProcessing; then mv postProcessing baseline20-postProcessing; fi
  date -u +%FT%TZ > baseline20-complete.txt
 fi
 for f in ptPa ptPa.gz yPlus yPlus.gz; do
  if test -f "20/$f"; then test ! -L "20/$f"; rm "20/$f"; fi
 done
 cp system/controlDict.binaryDecompose system/controlDict
 if test ! -f decomposition-complete.txt; then
  decomposePar -time 20 -force -noFunctionObjects > log.decomposePar 2>&1
  date -u +%FT%TZ > decomposition-complete.txt
 fi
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

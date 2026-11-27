#!/bin/bash
# Recreate the new TMPFS software cache from the EXISTING container; no image or host-library changes.
set -euo pipefail
runtime=/tmp/tbm-foam-runtime2412
if test -d "$runtime/foam/platforms/linux64GccDPInt32Opt"; then
 printf '%s\n' 'Runtime cache already present. Verify native-runtime-validation.json hashes before reuse.'
 exit 0
fi
mkdir -p "$runtime/foam/platforms" "$runtime/mpi-prefix/bin" "$runtime/mpi-prefix/share" "$runtime/mpi-prefix/etc" "$runtime/system-libs"
docker cp tbm-ramp-1121:/usr/lib/openfoam/openfoam2412/platforms/linux64GccDPInt32Opt "$runtime/foam/platforms/"
docker cp tbm-ramp-1121:/usr/lib/openfoam/openfoam2412/etc "$runtime/foam/"
docker cp tbm-ramp-1121:/usr/lib/x86_64-linux-gnu/. "$runtime/system-libs/"
docker cp -L tbm-ramp-1121:/lib64/ld-linux-x86-64.so.2 "$runtime/ld-linux-x86-64.so.2"
docker cp -L tbm-ramp-1121:/usr/bin/orterun "$runtime/mpi-prefix/bin/orterun"
docker cp -L tbm-ramp-1121:/usr/bin/orted "$runtime/mpi-prefix/bin/orted.real"
docker cp tbm-ramp-1121:/usr/share/openmpi "$runtime/mpi-prefix/share/"
docker cp tbm-ramp-1121:/etc/openmpi "$runtime/mpi-prefix/etc/"
printf '%s\n' 'Cache copied. Compare source/copy SHA-256 and run the four-rank dictionary check before CFD.'

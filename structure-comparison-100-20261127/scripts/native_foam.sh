#!/bin/bash
set -euo pipefail
runtime=/tmp/tbm-foam-runtime2412
export WM_PROJECT=OpenFOAM WM_PROJECT_VERSION=v2412 WM_PROJECT_DIR="$runtime/foam" FOAM_API=2412
export FOAM_ETC="$WM_PROJECT_DIR/etc" FOAM_APPBIN="$WM_PROJECT_DIR/platforms/linux64GccDPInt32Opt/bin" FOAM_LIBBIN="$WM_PROJECT_DIR/platforms/linux64GccDPInt32Opt/lib"
export FOAM_USER_LIBBIN="$runtime/userlib" FOAM_SITE_LIBBIN="$runtime/sitelib" WM_PROJECT_USER_DIR="$runtime/user"
export FOAM_JOB_DIR="$runtime/jobControl" FOAM_RUN="$runtime/run"
mkdir -p "$FOAM_JOB_DIR/runningJobs" "$FOAM_JOB_DIR/finishedJobs" "$FOAM_RUN"
export OPAL_PREFIX="$runtime/mpi-prefix"
export OMPI_MCA_mca_base_component_path="$runtime/system-libs/openmpi/lib/openmpi3"
export OMPI_MCA_btl_vader_single_copy_mechanism=none OMPI_MCA_pml=ob1 OMPI_MCA_btl=self,vader,tcp
export FOAM_SIGFPE=true FOAM_SETNAN=false OMP_NUM_THREADS=1
unset LD_LIBRARY_PATH
libpath="$FOAM_LIBBIN:$FOAM_LIBBIN/sys-openmpi:$FOAM_LIBBIN/dummy:$runtime/system-libs:$runtime/system-libs/pmix2/lib:$runtime/system-libs/openmpi/lib"
mode="$1"; shift
if test "$mode" = parallel; then
 command_name="$1";shift
 case "$command_name" in simpleFoam|foamListTimes|foamDictionary) ;; *) exit 2;; esac
 exec "$runtime/ld-linux-x86-64.so.2" --library-path "$libpath" "$runtime/mpi-prefix/bin/orterun" --mca btl_vader_single_copy_mechanism none -np 4 "$runtime/ld-linux-x86-64.so.2" --library-path "$libpath" "$FOAM_APPBIN/$command_name" "$@"
else
 case "$mode" in simpleFoam|foamListTimes|decomposePar|reconstructPar|checkMesh|foamDictionary) ;; *) exit 2;; esac
 exec "$runtime/ld-linux-x86-64.so.2" --library-path "$libpath" "$FOAM_APPBIN/$mode" "$@"
fi

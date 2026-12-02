#!/bin/bash
# HBT-HERONS on the L50N2048 snapshots, Setonix (Pawsey), CPU "work" partition.
# DRAFT, not yet run: check the executable path, modules and node count before use.
#
# Usage (from the run directory):
#   sbatch submit_hbt_L50N2048.sbatch                         # analyse all outputs
#   sbatch --export=ALL,START=40 submit_hbt_L50N2048.sbatch   # resume from output 40 to MaxSnapshotIndex
#
# Resuming: START must be the output after the last one that finished, and the run always goes to
# MaxSnapshotIndex. If you restart from an earlier output than your latest catalogue, delete the later
# catalogues first (the HBT-HERONS docs: TrackId values depend on SnapshotOfBirth, so mixed runs give
# invalid merger trees).
#
# Layout: hybrid MPI + OpenMP, few ranks per node. The ranks must not be pinned to fewer cores
# than there are OpenMP threads, otherwise the multithreaded parts (unbinding) slow down badly.

#SBATCH --job-name=hbt_L50N2048
#SBATCH --account=pawsey1164
#SBATCH --partition=work
#SBATCH --nodes=8
#SBATCH --ntasks-per-node=2
#SBATCH --cpus-per-task=64
#SBATCH --exclusive
#SBATCH --time=24:00:00
#SBATCH --output=logs/hbt_%j.out
#SBATCH --error=logs/hbt_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

EXEC="${EXEC:-$HOME/Codes/HBT-HERONS/build/HBT}"     # CHECK: location of the compiled executable
CONF="${CONF:-$PWD/hbt_L50N2048.conf}"
START="${START:-}"                                   # empty = analyse from MinSnapshotIndex
MAXIDX="${MAXIDX:-125}"                              # must equal MaxSnapshotIndex in the config

set +u
module load PrgEnv-gnu cray-hdf5-parallel            # CHECK: same modules as the HBT build (the example script needs only GCC, HDF5 and MPI)
set -u
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"

[ -x "$EXEC" ] || { echo "executable not found or not executable: $EXEC" >&2; exit 1; }
[ -f "$CONF" ] || { echo "config not found: $CONF" >&2; exit 1; }

if [ -n "$START" ]; then
  RANGE="$START $MAXIDX"        # restart: always give the end as well as the start
else
  RANGE=""
fi

echo "HBT-HERONS: ${SLURM_NTASKS} ranks x ${OMP_NUM_THREADS} threads on ${SLURM_JOB_NUM_NODES} node(s)"
echo "config=$CONF range='${RANGE:-all}' started $(date)"
module list 2>&1 || true

STATUS=0
srun --cpu-bind=cores -n "$SLURM_NTASKS" -c "$SLURM_CPUS_PER_TASK" \
  "$EXEC" "$CONF" $RANGE || STATUS=$?

echo "HBT-HERONS exited with status ${STATUS} at $(date)"
exit $STATUS

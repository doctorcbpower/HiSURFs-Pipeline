#!/bin/bash
# SWIFT DM-only run, L50N2048 (50 Mpc/h, 2048^3), on Setonix (Pawsey), CPU "work" partition.
# DRAFT, not yet run: check the modules, library paths and node count before use.
#
# Usage (from the run directory, which holds the parameter file, ICs/ and output_list.txt):
#   sbatch submit_L50N2048.sbatch
#   sbatch --nodes=16 submit_L50N2048.sbatch           # override the node count
#   sbatch --dependency=afterany:<jobid> submit_L50N2048.sbatch   # chain a continuation job
#
# Restarts: SWIFT writes restart files (see the Restarts section of the parameter file). If restart files
# exist in $RESTART_DIR the job continues from them, otherwise it starts from the ICs. SWIFT stops cleanly
# and writes restart files once it has run for Restarts:max_run_time hours, so keep that a little below
# the wall time requested here.
#
# Layout: SWIFT is hybrid MPI + threads, and uses fewer, larger ranks more efficiently, so this uses
# 2 ranks per node (one per socket) with 64 threads each. Do not use 128 ranks per node.
#
# Memory: Setonix work nodes have ~230 GB usable. The node count below is a guess from memory use
# (roughly 150-200 bytes per particle for 2048^3 particles plus the mesh); check the memory
# report in the first log before relying on it.

#SBATCH --job-name=L50N2048
#SBATCH --account=pawsey1164
#SBATCH --partition=work
#SBATCH --nodes=32
#SBATCH --ntasks-per-node=2
#SBATCH --cpus-per-task=64
#SBATCH --exclusive
#SBATCH --time=24:00:00
#SBATCH --output=logs/swift_%j.out
#SBATCH --error=logs/swift_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

# ---- settings (override with --export=ALL,NAME=value) ------------------------------------------------------
EXEC="${EXEC:-/scratch/pawsey1164/cpower/L50_N2048/swift_mpi}"
PARAM="${PARAM:-L50_N2048.yml}"
RESTART_DIR="${RESTART_DIR:-./restart}"     # must match Restarts:subdir in the parameter file

# ---- environment: same modules as at build time ------------------------------------------------------------
set +u   # the module system reads unset variables
module load PrgEnv-gnu cray-hdf5-parallel cray-fftw
set -u
# METIS and ParMETIS are shared libraries that SWIFT was linked against; add jemalloc here too if it was used.
PARMETIS_LIB=/software/setonix/2026.11/software/linux-sles15-zen3/gcc-14.2.0/parmetis-4.0.3-yz744pzkuuxel33ehadp3m5uhknh2gm4/lib
METIS_LIB=/software/setonix/2026.11/software/linux-sles15-zen3/gcc-14.2.0/metis-5.1.0-iejshytctboxbbp3afdizj5jacm5joyn/lib
export LD_LIBRARY_PATH="$PARMETIS_LIB:$METIS_LIB:${LD_LIBRARY_PATH:-}"
export OMP_NUM_THREADS=1   # SWIFT has its own thread pool; this stops other libraries adding threads

[ -x "$EXEC" ]  || { echo "executable not found or not executable: $EXEC" >&2; exit 1; }
[ -f "$PARAM" ] || { echo "parameter file not found: $PARAM" >&2; exit 1; }

# ---- start or restart --------------------------------------------------------------------------------------
if compgen -G "$RESTART_DIR/*.rst" > /dev/null; then
  RESTART_FLAG="--restart"
else
  RESTART_FLAG=""
fi

echo "SWIFT run: ${SLURM_NTASKS} ranks on ${SLURM_JOB_NUM_NODES} node(s), ${SLURM_CPUS_PER_TASK} threads per rank"
echo "restart flag: '${RESTART_FLAG:-none (fresh start)}'"
echo "exec=$EXEC param=$PARAM host=$(hostname) started $(date)"
module list 2>&1 || true

# $RESTART_FLAG is deliberately unquoted so it vanishes when empty.
STATUS=0
srun --cpu-bind=cores -n "$SLURM_NTASKS" -c "$SLURM_CPUS_PER_TASK" \
  "$EXEC" --cosmology --self-gravity --fof \
  --threads="$SLURM_CPUS_PER_TASK" \
  $RESTART_FLAG "$PARAM" || STATUS=$?

echo "SWIFT exited with status ${STATUS} at $(date)"
exit $STATUS

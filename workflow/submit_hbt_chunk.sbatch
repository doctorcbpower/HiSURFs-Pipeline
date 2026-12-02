#!/bin/bash
# Run HBT-HERONS on the outputs START..END (called by the Snakefile through `sbatch --wait`).
# The Snakefile sets START, END, --nodes and --time on the sbatch command line.
#
# Layout: hybrid MPI + OpenMP, 2 ranks per node (one per socket), 64 threads each. The ranks must not
# be pinned to fewer cores than there are OpenMP threads, hence --cpu-bind=cores with 64 cores per rank.

#SBATCH --job-name=hbt_chunk
#SBATCH --account=pawsey1164
#SBATCH --partition=work
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=2
#SBATCH --cpus-per-task=64
#SBATCH --exclusive
#SBATCH --time=01:00:00
#SBATCH --output=logs/hbt_%j.out
#SBATCH --error=logs/hbt_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

: "${START:?START is not set (the Snakefile passes it with --export)}"
: "${END:?END is not set (the Snakefile passes it with --export)}"
EXEC="${EXEC:-$HOME/Codes/HBT-HERONS/build/HBT}"
CONF="${CONF:-$PWD/hbt_L50N512.conf}"

set +u
module load PrgEnv-gnu cray-hdf5-parallel
set -u
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"

[ -x "$EXEC" ] || { echo "executable not found: $EXEC" >&2; exit 1; }
[ -f "$CONF" ] || { echo "config not found: $CONF" >&2; exit 1; }

# srun fails if SLURM_MEM_PER_CPU/GPU are set alongside SLURM_MEM_PER_NODE (exclusive job).
unset SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU

echo "HBT-HERONS outputs ${START}..${END}: ${SLURM_NTASKS} ranks x ${OMP_NUM_THREADS} threads, started $(date)"
srun --cpu-bind=cores -n "$SLURM_NTASKS" -c "$SLURM_CPUS_PER_TASK" "$EXEC" "$CONF" "$START" "$END"
echo "finished $(date)"

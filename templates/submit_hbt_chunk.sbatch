#!/bin/bash
# Run HBT-HERONS on the outputs START..END (called by the Snakefile through `sbatch --wait`).
# The Snakefile sets START, END, --nodes and --time on the sbatch command line.
#
# Layout: hybrid MPI + OpenMP, @NODE_RANKS@ ranks per node and @NODE_THREADS@ threads each (node: in the site file). The ranks
# must not be pinned to fewer cores than there are OpenMP threads, hence --cpu-bind=cores with that many cores per rank.

#SBATCH --job-name=hbt_chunk
#SBATCH --account=@ACCOUNT@
#SBATCH --partition=@PARTITION@
#SBATCH --nodes=@HBT_NODES@
#SBATCH --ntasks-per-node=@NODE_RANKS@
#SBATCH --cpus-per-task=@NODE_THREADS@
#SBATCH --exclusive
#SBATCH --time=@HBT_TIME@
#SBATCH --output=logs/hbt_%j.out
#SBATCH --error=logs/hbt_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

: "${START:?START is not set (the Snakefile passes it with --export)}"
: "${END:?END is not set (the Snakefile passes it with --export)}"
EXEC="${EXEC:-@HBT_EXEC@}"
CONF="${CONF:-@RUN_DIR@/hbt_@RUN_NAME@.conf}"

set +u
module load @MODULES_HBT@
set -u
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"

[ -x "$EXEC" ] || { echo "executable not found: $EXEC" >&2; exit 1; }
[ -f "$CONF" ] || { echo "config not found: $CONF" >&2; exit 1; }

# srun fails if SLURM_MEM_PER_CPU/GPU are set alongside SLURM_MEM_PER_NODE (exclusive job).
unset SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU SLURM_TRES_PER_TASK

echo "HBT-HERONS outputs ${START}..${END}: ${SLURM_NTASKS} ranks x ${OMP_NUM_THREADS} threads, started $(date)"
srun --cpu-bind=cores -n "$SLURM_NTASKS" -c "$SLURM_CPUS_PER_TASK" "$EXEC" "$CONF" "$START" "$END"
echo "finished $(date)"

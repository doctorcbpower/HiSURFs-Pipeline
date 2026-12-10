#!/bin/bash
# Merger trees for @RUN_NAME@: dhalos_trees build_trees on the HBT-HERONS catalogues. Written by setup_run.py.
# Run from the run directory (the paths in params_trees.txt are relative to it), after HBT-HERONS has
# finished every output:
#   sbatch submit_trees.sbatch
#
# build_trees is an MPI program that takes the parameter file as its only argument (dhalos_trees README:
# `mpirun -np N build_trees parameterfile`). It reads the subhalo catalogues in hbt/ and writes
# trees/tree.0.hdf5 to tree.<ntreefile-1>.hdf5. The rank count is a guess; check the memory and time of the
# first run with sacct.

#SBATCH --job-name=trees_@RUN_NAME@
#SBATCH --account=@ACCOUNT@
#SBATCH --partition=@PARTITION@
#SBATCH --nodes=@TREES_NODES@
#SBATCH --ntasks-per-node=@TREES_RANKS_PER_NODE@
#SBATCH --cpus-per-task=1
#SBATCH --exclusive
#SBATCH --time=@TREES_TIME@
#SBATCH --output=logs/trees_%j.out
#SBATCH --error=logs/trees_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs trees

EXEC="${EXEC:-@BUILD_TREES_EXEC@}"
PARAMS="${PARAMS:-params_trees.txt}"

set +u
module load @MODULES_TREES@
set -u

[ -x "$EXEC" ]   || { echo "executable not found: $EXEC" >&2; exit 1; }
[ -f "$PARAMS" ] || { echo "parameter file not found: $PARAMS" >&2; exit 1; }
[ -f redshift_list.txt ] || { echo "redshift_list.txt not found" >&2; exit 1; }

# srun refuses to start if the job environment carries conflicting settings. Two known cases on some systems:
#  - SLURM_MEM_PER_CPU/GPU set alongside SLURM_MEM_PER_NODE (exclusive job);
#  - SLURM_CPUS_PER_TASK != SLURM_TRES_PER_TASK (e.g. cpus-per-task=16 vs cpu=1), which happens when the
#    job was submitted from a shell that already had one of them set, or the #SBATCH line was edited.
# Drop the TRES variable and pass the CPUs per task to srun explicitly, so one value wins.
unset SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU SLURM_TRES_PER_TASK || true
CPT="${SLURM_CPUS_PER_TASK:-1}"
echo "build_trees: ${SLURM_NTASKS} ranks x ${CPT} cpu(s), started $(date)"
srun --cpu-bind=cores -n "$SLURM_NTASKS" -c "$CPT" "$EXEC" "$PARAMS"
echo "finished $(date)"

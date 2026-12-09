#!/bin/bash
# Merger trees for @RUN_NAME@: dhalos_trees build_trees on the HBT-HERONS catalogues. Written by setup_run.py.
# Run from the run directory (the paths in params_trees.txt are relative to it), after HBT-HERONS has
# finished every output:
#   sbatch submit_trees.sbatch
#
# TODO: the build_trees command line and its parallel layout are unconfirmed (this step has not been run from
# this repository). Check the srun line below against the dhalos_trees documentation before use. The reads are
# of the subhalo catalogues in hbt/, the output is trees/tree.0.hdf5 to tree.<ntreefile-1>.hdf5.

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

unset SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU || true
echo "build_trees: ${SLURM_NTASKS} ranks, started $(date)"
srun -n "$SLURM_NTASKS" "$EXEC" "$PARAMS"      # TODO: confirm the command line
echo "finished $(date)"

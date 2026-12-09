#!/bin/bash
# SWIFT DM-only run @RUN_NAME@ (@BOX_SIZE@ Mpc/h, @N_PART@^3), written by setup_run.py.
#
# Usage (from the run directory, which holds @RUN_NAME@.yml, ICs/ and output_list.txt):
#   sbatch submit_swift.sbatch
#   sbatch --dependency=afterany:<jobid> submit_swift.sbatch      # continue after a time-limited job
#
# Restarts: if restart files exist the job continues from them (--restart), otherwise it starts from the ICs.
# When the run reaches a_end the script creates the file `swift_done`, which the Snakemake workflow waits for
# before it analyses the final snapshot.

#SBATCH --job-name=swift_@RUN_NAME@
#SBATCH --account=@ACCOUNT@
#SBATCH --partition=@PARTITION@
#SBATCH --nodes=@SWIFT_NODES@
#SBATCH --ntasks-per-node=@SWIFT_RANKS_PER_NODE@
#SBATCH --cpus-per-task=@SWIFT_THREADS@
#SBATCH --exclusive
#SBATCH --time=@SWIFT_TIME@
#SBATCH --output=logs/swift_%j.out
#SBATCH --error=logs/swift_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

EXEC="${EXEC:-@SWIFT_EXEC@}"
PARAM="${PARAM:-@RUN_NAME@.yml}"
RESTART_DIR="${RESTART_DIR:-./restart}"
FINAL_SNAP="${FINAL_SNAP:-snapshots/snap_@MAX_INDEX4@/snap_@MAX_INDEX4@.hdf5}"   # last snapshot in output_list.txt

set +u
module load @MODULES_SWIFT@
set -u
export LD_LIBRARY_PATH="@PARMETIS_LIB@:@METIS_LIB@:${LD_LIBRARY_PATH:-}"
export OMP_NUM_THREADS=1

[ -x "$EXEC" ]  || { echo "executable not found: $EXEC" >&2; exit 1; }
[ -f "$PARAM" ] || { echo "parameter file not found: $PARAM" >&2; exit 1; }

if compgen -G "$RESTART_DIR/*.rst" > /dev/null; then RESTART_FLAG="--restart"; else RESTART_FLAG=""; fi
echo "SWIFT: ${SLURM_NTASKS} ranks on ${SLURM_JOB_NUM_NODES} node(s), restart flag '${RESTART_FLAG:-none}', started $(date)"

STATUS=0
srun --cpu-bind=cores -n "$SLURM_NTASKS" -c "$SLURM_CPUS_PER_TASK" \
  "$EXEC" --cosmology --self-gravity --fof \
  --threads="$SLURM_CPUS_PER_TASK" \
  $RESTART_FLAG "$PARAM" || STATUS=$?

echo "SWIFT exited with status ${STATUS} at $(date)"

# Tell the Snakemake workflow that the run is complete (only if it finished cleanly and wrote the last snapshot).
if [ $STATUS -eq 0 ] && [ -e "$FINAL_SNAP" ]; then
  touch swift_done
  echo "created swift_done"
fi
exit $STATUS

#!/bin/bash
# SWIFT DM-only run, L50N512 test (50 Mpc/h, 512^3), Setonix work partition.
# Same as the 2048^3 script apart from the size and the "finished" flag at the end.
#
# Usage (from the run directory, which holds L50_N512.yml, ICs/ and output_list.txt):
#   sbatch submit_L50N512.sbatch
#   sbatch --dependency=afterany:<jobid> submit_L50N512.sbatch      # continue after a time-limited job
#
# Restarts: if restart files exist the job continues from them (--restart), otherwise it starts from the ICs.
# When the run reaches a_end the script creates the file `swift_done`, which the Snakemake workflow waits for
# before it analyses the final snapshot.

#SBATCH --job-name=L50N512
#SBATCH --account=pawsey1164
#SBATCH --partition=work
#SBATCH --nodes=2
#SBATCH --ntasks-per-node=2
#SBATCH --cpus-per-task=64
#SBATCH --exclusive
#SBATCH --time=24:00:00
#SBATCH --output=logs/swift_%j.out
#SBATCH --error=logs/swift_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

EXEC="${EXEC:-/scratch/pawsey1164/cpower/L50_N2048/swift_mpi}"   # CHECK: same binary as the 2048^3 run
PARAM="${PARAM:-L50_N512.yml}"
RESTART_DIR="${RESTART_DIR:-./restart}"
FINAL_SNAP="${FINAL_SNAP:-snapshots/snap_0125/snap_0125.hdf5}"   # last snapshot in output_list.txt

set +u
module load PrgEnv-gnu cray-hdf5-parallel cray-fftw gsl/2.8
set -u
PARMETIS_LIB=/software/setonix/2026.11/software/linux-sles15-zen3/gcc-14.2.0/parmetis-4.0.3-yz744pzkuuxel33ehadp3m5uhknh2gm4/lib
METIS_LIB=/software/setonix/2026.11/software/linux-sles15-zen3/gcc-14.2.0/metis-5.1.0-iejshytctboxbbp3afdizj5jacm5joyn/lib
export LD_LIBRARY_PATH="$PARMETIS_LIB:$METIS_LIB:${LD_LIBRARY_PATH:-}"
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

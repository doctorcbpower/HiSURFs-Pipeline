#!/bin/bash
# monofonIC initial conditions for the 2048^3 box, hybrid MPI + OpenMP, on Setonix (work partition).
# DRAFT, not yet run: monofonIC ships no job script, so this follows the launch line in its README
# (mpirun -np <N> ./monofonIC <config>) using srun. Check every line marked CHECK.
#
# Usage, from the directory where the output should go (the ICs directory):
#   sbatch submit_monofonIC_N2048.sbatch                       # uses monofonIC_L50_N2048.conf
#   sbatch --nodes=24 submit_monofonIC_N2048.sbatch my.conf    # different node count / config
#
# Choosing the number of nodes: the memory needed grows with the number of grid cells, which is 64 times
# larger at 2048^3 than at 512^3. Take the peak memory of the 512^3 job (sacct -j <jobid> --format=JobID,MaxRSS,Elapsed),
# multiply by 64, add a margin, and divide by roughly 200 GB per node. Round up, and prefer a node count
# that divides 2048 evenly between the MPI ranks.

#SBATCH --job-name=monofonIC_N2048
#SBATCH --account=pawsey1164
#SBATCH --partition=work
#SBATCH --nodes=16                 # CHECK: see the memory estimate above
#SBATCH --ntasks-per-node=2        # one rank per socket
#SBATCH --cpus-per-task=64         # OpenMP threads per rank
#SBATCH --exclusive
#SBATCH --time=04:00:00            # CHECK: no timing yet at this size
#SBATCH --output=logs/monofonIC_%j.out
#SBATCH --error=logs/monofonIC_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

CONF="${1:-monofonIC_L50_N2048.conf}"
EXEC="${EXEC:-$HOME/software/monofonIC/build/monofonIC}"      # CHECK: the MPI build, not the serial one

# These must be the same modules the MPI build was compiled with, or the executable will not find its libraries.
set +u
module load PrgEnv-gnu cray-hdf5-parallel cray-fftw gsl/2.8   # CHECK: match the build
set -u

[ -x "$EXEC" ] || { echo "executable not found: $EXEC" >&2; exit 1; }
[ -f "$CONF" ] || { echo "config not found: $CONF" >&2; exit 1; }

# monofonIC reads its thread count from NumThreads in the config. Make it match the Slurm request in a
# copy of the config, so that the two cannot disagree.
RUNCONF="monofonIC_run_${SLURM_JOB_ID}.conf"
sed "s/^NumThreads.*/NumThreads      = ${SLURM_CPUS_PER_TASK}/" "$CONF" > "$RUNCONF"
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"

echo "monofonIC: ${SLURM_NTASKS} ranks x ${SLURM_CPUS_PER_TASK} threads on ${SLURM_JOB_NUM_NODES} nodes, config $CONF, started $(date)"
grep -E "^(GridRes|BoxLength|zstart|LPTorder|ParticleLoad|seed|filename|NumThreads)" "$RUNCONF"

srun --cpu-bind=cores -n "$SLURM_NTASKS" -c "$SLURM_CPUS_PER_TASK" "$EXEC" "$RUNCONF"

echo "finished $(date)"
ls -la "$(dirname "$(grep -E '^filename' "$RUNCONF" | head -1 | cut -d= -f2 | tr -d ' ')")" 2>/dev/null | head

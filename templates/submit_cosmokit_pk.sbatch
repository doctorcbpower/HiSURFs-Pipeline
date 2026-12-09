#!/bin/bash
# cosmokit power spectrum (and velocity spectra) of one SWIFT snapshot of @RUN_NAME@ (@N_PART@^3), written by setup_run.py.
# Submit from the spectra/ directory of the run: sbatch --export=ALL,INPUT=<snapshot.hdf5> submit_cosmokit_pk.sbatch
# The cosmokit build has not been tested on Setonix yet: check the modules, the build and the node count before use.
#
# cosmokit is OpenMP within a node and MPI across nodes (x-slab decomposition, so the number of ranks
# cannot exceed NMESH). Each rank reads its share of the particles in chunks and sends them to the slab
# that owns them, so no rank ever holds the whole snapshot.
#
# ---- Build once, on a login node, with the same modules as below ---------------------------------------------
#   module load PrgEnv-gnu cray-fftw cray-hdf5-parallel       # CHECK: config/setonix.mk suggests cray-hdf5
#   cd $HOME/software/cosmokit
#   make SYSTEM=setonix MPI=1 info      # shows what it will use; the dependency check names missing libraries
#   make SYSTEM=setonix MPI=1
# The setonix config has not been tried on Setonix yet (README). The likeliest problem is fftw3_omp, which
# the MPI build links as well as fftw3_mpi.
#
# ---- Test the build on the 512^3 run first (small, 1 node) and compare with your existing spectra ------------
#   sbatch --nodes=1 --time=00:30:00 \
#     --export=ALL,INPUT=/scratch/pawsey1164/cpower/L50_N512/snapshots/<snapshot_0125.hdf5>,NMESH=1024,OUT=pk_test_N512 \
#     submit_cosmokit_pk.sbatch
# The result should match L50_N512_snap_0125.pk and .pk.vel to round-off if the options are the same.
#
# ---- Production use ---------------------------------------------------------------------------------------
#   sbatch --export=ALL,INPUT=/scratch/pawsey1164/cpower/L50_N2048/snapshots/<snapshot_0125.hdf5> submit_cosmokit_pk.sbatch
#
# Units: the box size comes from the snapshot header (Header/BoxSize). For SWIFT that is in Mpc, not Mpc/h,
# so k comes out in 1/Mpc. Pass BOXSIZE=<value> to override, and use the same convention as your 128^3
# and 512^3 spectra so that the three can be compared.
#
# Memory: each grid is NMESH^3 doubles (69 GB at 2048^3). The node count below is a guess that allows
# several grids plus FFT work space; check the peak memory with sacct and adjust.

#SBATCH --job-name=cosmokit_pk
#SBATCH --account=@ACCOUNT@
#SBATCH --partition=@PARTITION@
#SBATCH --nodes=@PK_NODES@
#SBATCH --ntasks-per-node=2
#SBATCH --cpus-per-task=64
#SBATCH --exclusive
#SBATCH --time=@PK_TIME@
#SBATCH --output=logs/cosmokit_%j.out
#SBATCH --error=logs/cosmokit_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

# ---- settings (override with --export=ALL,NAME=value) ------------------------------------------------------
COSMOKIT="${COSMOKIT:-@COSMOKIT_EXEC@}"
INPUT="${INPUT:?set INPUT to the snapshot file, e.g. --export=ALL,INPUT=/path/to/snapshot_0125.hdf5}"
NMESH="${NMESH:-@PK_NMESH@}"          # FFT mesh per dimension; @N_PART@ = one cell per particle spacing
PTYPE="${PTYPE:-1}"             # particle type: 1 = dark matter
SCHEME="${SCHEME:-cic}"         # ngp | cic | tsc; the window is deconvolved by default
NELL="${NELL:-1}"               # 1 = monopole only
CHUNK="${CHUNK:-4194304}"       # particles per read chunk (cosmokit default)
OUT="${OUT:-pk_$(basename "${INPUT%.hdf5}")}"   # writes ${OUT}.pk and ${OUT}.pk.vel, like your earlier files
BOXSIZE="${BOXSIZE:-}"          # empty = use Header/BoxSize

# Shot noise is NOT subtracted (cosmokit default), matching your earlier spectra. Do not add
# --subtract-shot for ICs or other particles on a grid, where it drives P(k) negative.

[ -x "$COSMOKIT" ] || { echo "cosmokit executable not found or not executable: $COSMOKIT" >&2; exit 1; }
[ -f "$INPUT" ]    || { echo "snapshot not found: $INPUT" >&2; exit 1; }
[ "$SLURM_NTASKS" -le "$NMESH" ] || { echo "more ranks (${SLURM_NTASKS}) than mesh planes (${NMESH})" >&2; exit 1; }

# ---- environment: same modules as at build time ------------------------------------------------------------
set +u   # the module system reads unset variables
module load @MODULES_COSMOKIT@   # must match the build
set -u
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK"   # FFTW and the deposition loops use OpenMP
export OMP_PLACES=cores
export OMP_PROC_BIND=close
unset SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU SLURM_TRES_PER_TASK || true

BOX_FLAG=""
[ -n "$BOXSIZE" ] && BOX_FLAG="--box $BOXSIZE"

echo "cosmokit: ${SLURM_NTASKS} ranks on ${SLURM_JOB_NUM_NODES} node(s), ${SLURM_CPUS_PER_TASK} threads per rank"
echo "input=$INPUT nmesh=$NMESH ptype=$PTYPE scheme=$SCHEME nell=$NELL box='${BOXSIZE:-header}' out=$OUT"
echo "exec=$COSMOKIT host=$(hostname) started $(date)"
module list 2>&1 || true

# $BOX_FLAG is deliberately unquoted so it vanishes when empty.
STATUS=0
srun --cpu-bind=cores -n "$SLURM_NTASKS" -c "$SLURM_CPUS_PER_TASK" \
  "$COSMOKIT" --input "$INPUT" --nmesh "$NMESH" --ptype "$PTYPE" \
  --scheme "$SCHEME" --nell "$NELL" --velocity --chunk "$CHUNK" \
  --threads "$SLURM_CPUS_PER_TASK" $BOX_FLAG \
  --output "${OUT}.pk" || STATUS=$?

echo "cosmokit exited with status ${STATUS} at $(date)"
exit $STATUS

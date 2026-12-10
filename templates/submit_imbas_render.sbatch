#!/bin/bash
# imbas_renderer, layers mode: project one SWIFT snapshot of @RUN_NAME@ onto physical grids (HDF5), written by setup_run.py.
# The Snakefile submits this once per (view, snapshot) with `sbatch --wait`; it can also be used by hand:
#   sbatch --export=ALL,INPUT=<snap_NNNN.hdf5>,OUT=render/full_box/grid_NNNN.hdf5,VIEW_ARGS="-xc 25 -yc 25 -zc 25 -lbox 50" submit_imbas_render.sbatch
# (view options containing a comma, such as -image_size 1920,1080, go in a file: ARGS_FILE=<file>)
#
# Why layers mode: it writes the projected mass surface density (and the mass-weighted log10 velocity dispersion
# of the dark matter) as float grids, not coloured PNGs. Colour map, density limits, gamma and so on are then chosen
# afterwards, in analysis/render_frames.ipynb, with the same limits for every frame of a movie.
#
# Layers mode runs on one MPI task with OpenMP, so a single task with the cores of one node is used.
# Build imbas_renderer once on a login node (its README; scripts/setonix/build.sh) with the modules below.

#SBATCH --job-name=imbas_render
#SBATCH --account=@ACCOUNT@
#SBATCH --partition=@PARTITION@
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=@RENDER_CPUS@
#SBATCH --mem=@RENDER_MEM@
#SBATCH --time=@RENDER_TIME@
#SBATCH --output=logs/render_%j.out
#SBATCH --error=logs/render_%j.err

set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$PWD}"
mkdir -p logs

IMBAS="${IMBAS:-@IMBAS_EXEC@}"
INPUT="${INPUT:?set INPUT to the snapshot file (--export=ALL,INPUT=...)}"
OUT="${OUT:?set OUT to the grid file to write (--export=ALL,OUT=...)}"
# imbas_renderer view options (-xc -yc -zc -lbox -depth -image_size -layer_ngb -spin -tilt ...), either in a file
# (ARGS_FILE, what the Snakefile uses, since --export cannot carry commas) or directly in VIEW_ARGS.
VIEW_ARGS="${VIEW_ARGS:-}"
[ -n "${ARGS_FILE:-}" ] && VIEW_ARGS="$(cat "$ARGS_FILE")"

[ -x "$IMBAS" ] || { echo "imbas_renderer not found or not executable: $IMBAS" >&2; exit 1; }
[ -f "$INPUT" ] || { echo "snapshot not found: $INPUT" >&2; exit 1; }
mkdir -p "$(dirname "$OUT")"

set +u
module load @MODULES_IMBAS@     # must match the build
set -u
export OMP_NUM_THREADS="$SLURM_CPUS_PER_TASK" OMP_PLACES=cores OMP_PROC_BIND=close
unset SLURM_MEM_PER_CPU SLURM_MEM_PER_GPU SLURM_TRES_PER_TASK || true

# Write under a temporary name and rename at the end, so that an interrupted job never leaves a half-written
# grid that the workflow could take for a finished one.
TMP="${OUT}.partial"
rm -f "$TMP"

echo "imbas_renderer layers: input=$INPUT out=$OUT args='$VIEW_ARGS' threads=$OMP_NUM_THREADS"
echo "started $(date) on $(hostname)"
# SWIFT snapshots are in Mpc and -units 0 means simulation units, so the view options are in Mpc too.
# $VIEW_ARGS is deliberately unquoted so that it splits into separate arguments.
srun -n 1 -c "$SLURM_CPUS_PER_TASK" "$IMBAS" -isHDF5 -dark_matter -units 0 \
    -input "${INPUT%.hdf5}" -layers "$TMP" $VIEW_ARGS
mv "$TMP" "$OUT"
[ -s "$OUT" ]
echo "finished $(date)"

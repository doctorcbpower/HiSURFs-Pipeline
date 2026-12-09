#!/bin/bash
# Driver: keeps running Snakemake until every chunk has been analysed and pruned (and archived, if archive.enabled).
# It uses one core and mostly sleeps; the real work is done by the sbatch jobs
# that the Snakefile submits.
#
# Usage, from the workflow directory (the one holding the Snakefile):
#   sbatch run_snakemake.sbatch
# For a run longer than the wall time, chain a second driver:
#   sbatch --dependency=afterany:<jobid> run_snakemake.sbatch
# It is safe to start it before SWIFT has produced anything: it waits for snapshots to appear.

#SBATCH --job-name=snakemake_driver
#SBATCH --account=pawsey1164
#SBATCH --partition=work
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --time=24:00:00
#SBATCH --output=logs/driver_%j.out
#SBATCH --error=logs/driver_%j.err

set -uo pipefail
# The flags/ directory and the relative paths in the Snakefile depend on the working directory, so it is
# fixed here instead of relying on where sbatch was called from (two drivers started from different
# directories end up with different flags/ and a Snakemake LockException).
WORKDIR="${WORKDIR:-/scratch/pawsey1164/cpower/L50_N512/workflow}"   # CHECK: the run directory's workflow/ folder
cd "$WORKDIR"
mkdir -p logs flags

# Snakemake lives in this environment (CHECK: change if you installed it elsewhere).
source "$HOME/software/myenv_3.11/bin/activate"

POLL=600   # seconds between passes while waiting for SWIFT to write more snapshots

# Number of the last chunk, read from the same config the Snakefile uses.
LAST=$(python -c "import yaml; c=yaml.safe_load(open('config.yaml')); print(c['max_index'] // c['chunk_size'])")
FINAL_FLAG=$(printf "flags/prune_%03d.done" "$LAST")
# With archiving on, the run is only finished once the archive flag exists (a dry run writes its own flag).
ARCHIVE_FLAG=$(python -c "import yaml; c=yaml.safe_load(open('config.yaml')).get('archive',{}); print(('flags/archive.done' if c.get('execute') else 'flags/archive_dryrun.done') if c.get('enabled') else '')")
[ -n "$ARCHIVE_FLAG" ] && FINAL_FLAG="$ARCHIVE_FLAG"

while [ ! -e "$FINAL_FLAG" ]; do
  # One pass: do whatever is ready now. --rerun-incomplete cleans up after an interrupted job.
  snakemake --cores 1 --latency-wait 120 --rerun-incomplete
  STATUS=$?
  if [ $STATUS -ne 0 ]; then
    echo "snakemake failed with status $STATUS at $(date); stopping so the problem can be looked at" >&2
    exit $STATUS
  fi
  [ -e "$FINAL_FLAG" ] && break
  echo "waiting for more snapshots ($(date))"
  sleep "$POLL"
done

echo "all chunks analysed and pruned at $(date)"

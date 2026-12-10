# Workflow notes

The Snakemake workflow runs HBT-HERONS on chunks of snapshots and then deletes the snapshots that are not being kept, while SWIFT is still writing. The design is described at the top of `Snakefile`; this file records what went wrong when it was first run on a cluster and how each problem was fixed. All the fixes are already in the scripts here.

## Running it

From the workflow directory inside the run directory:

1. Set `run_dir` in `config.yaml` and, for the first pass, `prune_dry_run: true`.
2. Check what Snakemake would do: `snakemake -n`.
3. Start the driver with `sbatch run_snakemake.sbatch`. It loops, running whatever chunks are ready, and waits for SWIFT to write more.
4. Once the dry run lists only the snapshots you expect to lose, remove the files `flags/prune_*.done`, set `prune_dry_run: false` and let the driver run again.

For a run that outlasts the driver's wall time, chain another driver with `sbatch --dependency=afterany:<jobid> run_snakemake.sbatch`.

## Problems met and their fixes

- A rule exited with status 143 and an empty log. The shell was running with `set -e`, so a failed `sbatch --wait` ended the rule before `sacct` could record the job. The `sbatch` line now ends in `|| true` and success is decided by looking for COMPLETED in the `sacct` record.
- `srun: SLURM_MEM_PER_CPU, SLURM_MEM_PER_GPU, and SLURM_MEM_PER_NODE are mutually exclusive`. Snakemake exports `SLURM_MEM_PER_CPU`, which clashes with the node-level setting in an exclusive job. The variable is removed with `env -u` where the job is submitted, and unset again in `submit_hbt_chunk.sbatch` before `srun`.
- SWIFT stopped with "parameter file not found: L50_N512.yml". The parameter file and `output_list.txt` must be in the directory SWIFT is started from; symlink them into the run directory.
- Snakemake found nothing to do, or two drivers disagreed, with a `LockException`. The `flags/` directory and all relative paths depend on the directory Snakemake is started from. `run_snakemake.sbatch` now changes into one fixed directory (`WORKDIR`). If two drivers were started, cancel one and run `snakemake --unlock`.
- Flags left over from an earlier attempt made the workflow believe chunks were done. Move `flags/*.done`, `swift_done` and `hbt/` aside before a fresh run.
- A driver submitted during a maintenance reservation stayed pending (`ReqNodeNotAvail`). Use a shorter `--time`, or run the driver in tmux on a login node.
- Snapshots were not being removed. A pruning pass with `prune_dry_run: true` writes its flag without deleting anything, so Snakemake then treats those chunks as done. To prune for real, remove `flags/prune_*.done` and set `prune_dry_run: false`. Separately, on L50_N512 the driver reached its wall-time limit before pruning had caught up with the chunks, which left several snapshots on scratch.

## Still to do

- Compare chunked and unchunked HBT-HERONS output for outputs 0 to 9.
- For the 2048^3 run, make the driver resubmit itself.

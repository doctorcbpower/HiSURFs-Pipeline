# HBT-HERONS

This step builds subhalo catalogues, and the tracking information the merger trees need, from the SWIFT snapshots and their inline FoF group IDs.

## Inputs and outputs

- Inputs: `snapshots/snap_NNNN/` and the FoF group IDs inside them, in the run directory on scratch.
- Outputs: `hbt/NNN/SubSnap_NNN.*.hdf5` in the run directory, one set per output.

## Running it

In normal use it is run by the Snakemake workflow (`workflow/`), five outputs at a time, while SWIFT is still writing. The chunk script is `submit_hbt_chunk.sbatch` (template in `templates/`, written into the run's `workflow/` by `setup_run.py`), which runs

```bash
srun --cpu-bind=cores -n 2 -c 64 HBT <config> <start> <end>
```

on one node, with the ranks and threads per node from the `node:` block of the site file. By hand, `templates/submit_hbt_chunk.sbatch` with `START` and `END` set runs a range as one job.

## Configuration

`templates/hbt.conf` is the configuration for a DM-only SWIFT run with distributed output. `setup_run.py` fills in the run directory and sets `MaxSnapshotIndex` to the number of outputs minus one, the same value as `max_index` in `workflow/config.yaml`.

## Things to know

- Outputs must be run in order, because each catalogue builds on the previous one. When restarting from an earlier output, delete the later catalogues first, otherwise the tracks mix and the trees are invalid.
- Ranks must not be pinned to fewer cores than there are OpenMP threads.
- Build HBT-HERONS as its own documentation says, with the modules the job script loads (`docs/SETUP.md`).

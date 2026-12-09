# HiSURFs_Pipeline

Run a dark-matter-only N-body simulation on Setonix and turn it into merger trees: monofonIC for initial conditions, SWIFT with inline friends-of-friends, HBT-HERONS for subhalo catalogues, dhalos_trees for merger trees, cosmokit for power spectra.

## Quickstart

1. Build the software once: SWIFT, HBT-HERONS, dhalos_trees, cosmokit, monofonIC, and a Python environment with Snakemake and PyYAML. See `docs/HOWTO.md`.

2. Describe the run. Copy `example_run.yaml` and set the scratch directory, the paths to the executables, and the run parameters: box size, resolution, cosmology, snapshot cadence and node counts.

3. Generate the run directory, on Setonix, from a checkout of this repository.

   ```bash
   python3 setup_run.py my_run.yaml            # add --dry-run to see what it would write
   ```

   This makes `<scratch_dir>/<name>/` with the monofonIC and SWIFT configuration, the output and redshift lists, the HBT-HERONS configuration, the Snakemake workflow and the submission scripts for every step, with the softening, mesh, scale factors and snapshot range derived from your parameters. It submits nothing. Re-running it leaves existing files that differ alone unless you give `--force`. `STEPS.md` in the run directory lists the next steps with its real paths.

4. Run the steps from the run directory, in order.

   ```bash
   cd $RUN/ICs && sbatch submit_monofonIC.sbatch            # initial conditions
   cd $RUN && sbatch submit_swift.sbatch                    # SWIFT with inline FoF; resubmit with --dependency=afterany:<jobid> if it outlasts the wall time
   cd $RUN/workflow && snakemake -n && sbatch run_snakemake.sbatch   # HBT-HERONS and pruning, while SWIFT is still writing
   ```

   The workflow starts with `prune_dry_run: true`. When the dry run lists only the snapshots you expect to lose, remove `flags/prune_*.done`, set it to false and start the driver again. With `archive.enabled` set, the workflow copies the products to Acacia when the run has finished.

5. Merger trees (`trees/README.md`) and power spectra (`spectra/README.md`).

   ```bash
   cd $RUN && sbatch submit_trees.sbatch
   cd $RUN/spectra && sbatch --export=ALL,INPUT=<snapshot.hdf5> submit_cosmokit_pk.sbatch
   ```

6. Record the run in `runs/<box>/`: the config YAML, the `swift_parameters_as_run.txt` that SWIFT wrote, a `RUN.md`, and plots in `figures/`.

## Layout

```
setup_run.py    makes a run directory from a YAML file (example_run.yaml)
templates/      the configuration and submission-script templates it fills in
ics/            notes on monofonIC
swift/          notes on SWIFT, and the output list generator
hbt/            notes on HBT-HERONS
trees/          notes on dhalos_trees
spectra/        notes on cosmokit
workflow/       the Snakefile, and tools/ for archiving and performance reports
analysis/       figure scripts
runs/           one folder per run: parameters, RUN.md, figures
docs/           HOWTO: building the software and the details of each step
```

Data are not in git. Masses are in M_sun/h and lengths in Mpc/h unless a label says otherwise.

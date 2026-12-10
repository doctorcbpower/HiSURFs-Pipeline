# HiSURFs_Pipeline

A pipeline set up for running large dark-matter-only box simulations on a Slurm cluster and turning them into merger trees: monofonIC for initial conditions, SWIFT with inline friends-of-friends, HBT-HERONS for subhalo catalogues, dhalos_trees for merger trees, cosmokit for power spectra.

## Machine settings

Nothing in this repository is specific to one machine. The Slurm account and partition, scratch directory, node layout (ranks per node, threads per rank), module lists, executable paths and archive remote are read from a site file that you keep outside the repository. Start from `site.example.yaml`; `docs/SETUP.md` explains where `setup_run.py` looks for it and how to keep one per machine.

## Quickstart

1. Build the software once: SWIFT, HBT-HERONS, dhalos_trees, cosmokit, monofonIC, and a Python environment with Snakemake and PyYAML. See `docs/SETUP.md`.

2. Describe the machine and the run. Copy `site.example.yaml` to `site.yaml` (or `~/.config/hisurfs/site.yaml`) and fill in your Slurm account, scratch directory, executable paths and archive remote; `site.yaml` is git-ignored, so nothing site-specific is committed. Then copy `example_run.yaml` and set the run parameters: box size, resolution, cosmology, snapshot cadence and node counts. A value in the run YAML overrides the site file.

3. Generate the run directory, on the cluster, from a checkout of this repository.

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

   The workflow also measures a cosmokit power spectrum of each snapshot (`spectra` in its config) before the snapshot can be pruned. It starts with `prune_dry_run: true`. When the dry run lists only the snapshots you expect to lose, remove `flags/prune_*.done`, set it to false and start the driver again. With `archive.enabled` set, the workflow copies the products to the archive remote when the run has finished.

5. Images and movies (optional, `render/README.md`). With `render.enabled: true` the workflow projects each snapshot with imbas_renderer, either alongside the run or afterwards with `snakemake render_all`. The output is grids, not coloured images; `analysis/render_frames.ipynb` applies colour maps and limits locally.

6. Merger trees (`trees/README.md`). Power spectra are made by the workflow in step 4 (`spectra/README.md`); to measure one by hand, use `spectra/submit_cosmokit_pk.sbatch`.

   ```bash
   cd $RUN && sbatch submit_trees.sbatch
   ```

7. Record the run: keep the run YAML, the `swift_parameters_as_run.txt` that SWIFT wrote, notes and plots with your site file, in a repository of your own (`docs/SETUP.md`).

## How the run directory is made

`setup_run.py` reads one YAML file (`example_run.yaml` documents every key), works out the values that follow from it, and fills in the files in `templates/`. A template is an ordinary configuration or submission script with `@NAME@` where a run-specific value goes. The script stops with an error if a template has a placeholder it has no value for, so nothing is written half-filled.

The YAML has six parts:

- `run`: the name; the scratch directory (the run goes in `<scratch_dir>/<name>/`), the Slurm account and the partition normally come from `site.yaml`.
- `executables` and `modules` (normally in `site.yaml`): where each program lives and which modules each step loads. An executable you leave out is written as `UNSET_<name>`, and the script that needs it stops with a clear message; `setup_run.py` lists the ones that are missing.
- `simulation`: box size in Mpc/h, particles per dimension, start and end redshift, seed, cosmology (h, Omega_m, Omega_b, sigma_8, n_s), softening fraction, mesh factor, the minimum FoF group size and whether SWIFT uses METIS rather than ParMETIS for its domain decomposition.
- `snapshots`: the first output redshift, the cadence, how many full snapshots to keep, and how many outputs HBT-HERONS handles per job.
- `resources`: nodes, ranks, threads and wall time for each step. Only the node counts for the initial conditions and SWIFT are required.
- `render`, `spectra`, `workflow` and `archive`: whether imbas_renderer projects each snapshot (mode, cadence, views), whether cosmokit measures a power spectrum of each snapshot (and how often), how many Snakemake jobs run at once, whether the first pruning pass is a dry run, the number of tree files, and the the archive remote copy.

These are derived from it, so they cannot disagree between files:

- The universe is flat, so Omega_lambda is 1 minus Omega_m and Omega_cdm is Omega_m minus Omega_b. The start and end scale factors come from the redshifts, and the particle mass from Omega_m, the box and the particle number.
- The comoving softening is the softening fraction times the mean spacing, box / (particles x h) in Mpc (a fraction of 0.04 is 1/25). The gravity mesh is the mesh factor times the particle number. The physical softening cap equals the comoving softening, so it stays comoving for the whole run.
- The output list is uniform in cosmic time. Each entry of `snapshots.segments` is a redshift reached and a spacing in Myr, and the last step of each segment is shortened to land on the segment's end. The number of outputs gives `max_index`, which sets the SWIFT final-snapshot flag, the HBT-HERONS `MaxSnapshotIndex`, the Snakemake settings and the last tree input. `redshift_list.txt` for the tree code is made from the same list.
- SWIFT's `max_run_time` is the wall time minus one hour, so it stops cleanly and writes restart files.

The result is:

```
<scratch_dir>/<name>/
  RUN_CONFIG.yaml  SITE_CONFIG.yaml  STEPS.md   the YAML you gave, the site file it was combined with, and the next steps with real paths
  <name>.yml  submit_swift.sbatch    SWIFT parameters and job script
  output_list.txt  redshift_list.txt
  hbt_<name>.conf                    HBT-HERONS configuration
  params_trees.txt  submit_trees.sbatch
  ICs/       monofonIC.conf  submit_monofonIC.sbatch
  workflow/  Snakefile  config.yaml  run_snakemake.sbatch  submit_hbt_chunk.sbatch  submit_imbas_render.sbatch  tools/
  spectra/   submit_cosmokit_pk.sbatch
  render/    grids from imbas_renderer, if render.enabled (render/<view>/grid_NNNN.hdf5)
  logs/
```

SWIFT then adds `snapshots/`, `fof_output_NNNN.hdf5` and `restart/` here, and HBT-HERONS adds `hbt/`.

To change what every run gets, edit the template and run `setup_run.py` again for new runs. To change one run, edit its files on scratch; re-running `setup_run.py` leaves those edits alone, and prints which files differ, unless you give `--force`.

## Layout

```
setup_run.py    makes a run directory from a YAML file (example_run.yaml) and a site file (site.example.yaml)
templates/      the configuration and submission-script templates it fills in
ics/            notes on monofonIC
swift/          notes on SWIFT, and the output list generator
hbt/            notes on HBT-HERONS
trees/          notes on dhalos_trees
spectra/        notes on cosmokit
render/         notes on imbas_renderer (layers mode) and the colouring notebook
workflow/       the Snakefile, and tools/ for archiving and performance reports
analysis/       render_frames.ipynb (colours imbas_renderer grids)
docs/           SETUP: what to build and how the site file works
```

Data are not in git. Masses are in M_sun/h and lengths in Mpc/h unless a label says otherwise.

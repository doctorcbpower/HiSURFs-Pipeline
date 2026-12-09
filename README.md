# HiSURFs_Pipeline

Run a dark-matter-only N-body simulation on Setonix and turn it into merger trees: monofonIC for initial conditions, SWIFT with inline friends-of-friends, HBT-HERONS for subhalo catalogues, dhalos_trees for merger trees, cosmokit for power spectra.

## Quickstart

Replace `<box>` with the run name (for example `L50_N512`) and `$RUN` with its directory on scratch (for example `/scratch/pawsey1164/cpower/L50_N512`).

1. Build the software once: SWIFT, HBT-HERONS, dhalos_trees, cosmokit, and a Python environment with Snakemake. See `docs/HOWTO.md`.

2. Set up the run.

   ```bash
   mkdir -p runs/<box> $RUN/ICs
   cp -r workflow $RUN/workflow
   ```

   Put the SWIFT parameter file, built from `runs/L50_N512` as a starting point, in `$RUN`.

3. Make the initial conditions with monofonIC (`ics/README.md`) and put them in `$RUN/ICs/`.

4. Make the output list.

   ```bash
   cd $RUN && python3 <repo>/swift/make_output_list.py      # writes output_list.txt
   ```

5. Run SWIFT. Resubmit with a dependency if it outlasts the wall time; it restarts from `restart/` by itself.

   ```bash
   cd $RUN && sbatch <repo>/runs/L50_N512/submit_L50N512.sbatch
   sbatch --dependency=afterany:<jobid> <repo>/runs/L50_N512/submit_L50N512.sbatch
   ```

6. Run HBT-HERONS and prune with Snakemake, while SWIFT is still writing. Copy `hbt/hbt_template.conf` to `$RUN`, fill in the placeholders, then edit `$RUN/workflow/config.yaml` (`run_dir`, `hbt_conf`, `max_index`) and set `prune_dry_run: true` for a first pass.

   ```bash
   cd $RUN/workflow
   snakemake -n                    # check what it would do
   sbatch run_snakemake.sbatch
   ```

   When the dry run lists only the snapshots you expect to lose, remove `flags/prune_*.done`, set `prune_dry_run: false` and start the driver again.

7. Build the merger trees (`trees/README.md`).

8. Measure power spectra (`spectra/README.md`).

   ```bash
   sbatch --export=ALL,INPUT=<snapshot.hdf5>,NMESH=<mesh> <repo>/spectra/submit_cosmokit_pk.sbatch
   ```

9. Archive to Acacia. The Snakemake driver can do this itself once the last chunk has been pruned: set `archive.enabled`, `archive.remote` and (after reading the dry-run log, `workflow/logs/archive.log`) `archive.execute: true` in `workflow/config.yaml`. It verifies that every product exists, copies the keep-list with rclone and checks the copy. To do it by hand, read the dry run, then add `--execute`.

   ```bash
   python3 workflow/tools/archive_and_clean.py --run-dir $RUN --remote <rclone remote:path> --max-index <last output>
   ```

10. Record the run in `runs/<box>/`: the parameter files, the `swift_parameters_as_run.txt` that SWIFT wrote, a `RUN.md`, and plots in `figures/`.

## Layout

```
ics/            monofonIC configuration
swift/          output list generator, notes on running SWIFT
hbt/            HBT-HERONS configuration template
trees/          dhalos_trees parameter template
spectra/        cosmokit submission script
workflow/       Snakemake workflow, and tools/ for archiving and performance reports
analysis/       figure scripts
runs/           one folder per run: parameters, RUN.md, figures
docs/           HOWTO: building the software and the details of each step
```

Data are not in git. Masses are in M_sun/h and lengths in Mpc/h unless a label says otherwise.

# HiSURFs_Pipeline

Initial conditions, SWIFT runs, HBT-HERONS merger trees and analysis for the Hi-SURFS rerun: a dark-matter-only 50 Mpc/h box with fine snapshot spacing from z=30 to z=4, built to provide merger trees for the Shark high-redshift paper (Lagos et al. 2026). Everything is run on Setonix at Pawsey.

## Status

All four boxes have now been run, at 128^3, 512^3, 1024^3 and 2048^3 particles.

- L50_N128 (128^3): finished. A quick test of the whole chain.
- L50_N512 (512^3): finished. Used to validate the pipeline, including the Snakemake workflow, before committing to the larger boxes. Compared with L50_N128 in `docs/convergence_N128_N512.md`.
- L50_N1024 (1024^3): finished. Run records are TODO: there is no `runs/L50_N1024/` folder in the repository yet.
- L50_N2048 (2048^3): finished. The target run for the Shark merger trees. The `RUN.md` and configuration in `runs/L50_N2048/` still describe the draft setup and need updating to what was run.

Only L50_N128 and L50_N512 have been analysed so far (`analysis/`, `docs/`).

## What the pipeline does

The initial conditions are made with monofonIC (`ics/`). SWIFT then evolves them from z=99 to z=4, writing 126 outputs (10 Myr apart to z=6, then 15 Myr) and running friends-of-friends inline at every output. HBT-HERONS builds the subhalo catalogues and merger trees from those outputs, five outputs at a time. Once a chunk has been through HBT, the full snapshots that are not being kept are deleted (every tenth snapshot and the last one are kept, and the FoF and HBT catalogues are always kept). The Snakemake workflow in `workflow/` automates the last two steps while SWIFT is still running. The retained snapshots and the catalogues are copied to Acacia.

## Layout

```
ics/            monofonIC configuration(s) used to make the initial conditions
runs/           one folder per run: SWIFT and HBT configuration, submission scripts, RUN.md (L50_N1024 still to be added)
workflow/       Snakemake workflow (HBT in chunks, then pruning) and its Slurm scripts
workflow/tools/ archive-to-Acacia and performance-report scripts
analysis/       scripts that make the comparison figures; analysis/README.md explains the order
results/        figures and the small IC power-spectrum files
docs/           written-up results; docs/HOWTO.md covers the build and run from scratch
```

For building the software and running a box from scratch, start with `docs/HOWTO.md`. For what was run and what was found, start with the `RUN.md` in each run folder. It records what was run, on how many nodes, how long it took, with which software versions, and what was found.

## Reproducing

Initial conditions: see `ics/README.md`.

SWIFT: `sbatch runs/L50_N512/submit_L50N512.sbatch` from a run directory that contains the parameter file, `ICs/` and `output_list.txt`. The file `runs/*/swift_parameters_as_run.txt` is what SWIFT recorded as actually used, and is the record of a finished run. The parameter file for a new run is written in its run directory on scratch; `runs/L50_N2048/L50_N2048.yml` is the draft for the 2048^3 box.

Workflow: copy `workflow/` into the run directory, set `run_dir` in `config.yaml`, then `sbatch run_snakemake.sbatch`. The workflow is described at the top of `workflow/Snakefile`. Set `prune_dry_run: true` first and check what it would delete.

Analysis: set `HISURFS_DATA` to the folder that holds `N128/` and `N512/` and follow `analysis/README.md`.

## Where the data are

- Local copies of the z=4 snapshot, FoF catalogue and HBT catalogues for L50_N128 and L50_N512 were used for the comparison.
- Acacia location for all four boxes: TODO (bucket and path to be added once the transfers are verified).

## Conventions

Masses are in M_sun/h and lengths in Mpc/h unless a label says otherwise. Positions from HBT are comoving. Radii quoted as physical kpc are converted with the scale factor and h, as stated on the relevant plot. SURFS cosmology (Planck 2016): h=0.6751, Omega_m=0.3121, Omega_b=0.0491, n_s=0.9653, sigma_8=0.815.

## Open items

- Add `runs/L50_N1024/`, and update `runs/L50_N2048/` with the configuration, software, cost and results of the runs as they were made.
- Record which SWIFT build each box used (the records differ; see `docs/HOWTO.md`).
- Archive the retained snapshots and catalogues of all four boxes to Acacia, and fill in the location above.
- Compare HBT run in chunks of five outputs against one continuous run for outputs 0 to 9.
- Check which snapshots of L50_N512 were left unpruned after the workflow reached its time limit.
- Check the `Omega_L` value in the monofonIC configuration (see `ics/README.md`).

## Licence

TODO.

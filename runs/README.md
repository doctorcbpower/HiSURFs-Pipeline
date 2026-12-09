# Runs

One folder per run, holding the configuration and parameter files used, the record of what was run, and the plots made from it. The pipeline itself is described in the top-level `README.md`.

## Contents of a run folder

- `RUN.md`: what was run, on how many nodes, how long it took, which software versions, and what was found.
- SWIFT: the parameter file written for the run (where kept), `swift_parameters_as_run.txt` (what SWIFT recorded as used, and the record of the run), `output_list.txt` and the submission script.
- HBT-HERONS: the configuration, `hbt_<box>.conf`, and its parameter log.
- `figures/`: plots of mass functions, power spectra and projections for this run, made with the scripts in `analysis/` and `spectra/`.

Data are not in git (see `.gitignore`); they live on scratch and, once archived, on Acacia (location: TODO).

## The Hi-SURFS boxes

The runs so far are a dark-matter-only, 50 Mpc/h box with SURFS (Planck 2016) cosmology and fine snapshot spacing from z=30 to z=4, built to provide merger trees for the Shark high-redshift paper (Lagos et al. 2026).

- `L50_N128` (128^3): a quick test of the whole chain.
- `L50_N512` (512^3): used to validate the pipeline, including the Snakemake workflow, before the larger boxes.
- `L50_N1024` (1024^3): run; no folder yet (TODO).
- `L50_N2048` (2048^3): the target run. The `RUN.md` and configuration here still describe the draft setup and need updating to what was run.

Plots and write-ups that involve two runs are kept apart from the per-run folders:

- `comparison_N128_N512/`: mass functions, power spectra, matched halo properties and projections at z=4, and the initial-condition spectra. Its `README.md` is the written-up comparison.
- `comparison_N512_N2048/`: initial-condition power spectra and velocity spectra (`figures/`).

Only L50_N128 and L50_N512 have been analysed in full so far.

## Adding a run

1. Make `runs/<box>/`.
2. Copy and edit the SWIFT parameter file and submission script from the nearest existing run, and generate `output_list.txt` with `swift/make_output_list.py`.
3. Copy `hbt/hbt_template.conf`, replace the placeholders, and set `MaxSnapshotIndex`.
4. After the run, add `swift_parameters_as_run.txt`, write `RUN.md`, and put its plots in `figures/`.

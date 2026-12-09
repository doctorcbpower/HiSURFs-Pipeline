# Power spectra (cosmokit)

This step measures the matter power spectrum, and the velocity spectra, of a snapshot with cosmokit (https://github.com/doctorcbpower/cosmokit). It is OpenMP within a node and MPI across nodes, with an x-slab decomposition, so the number of ranks cannot exceed the mesh size.

## Running

`setup_run.py` writes the script into `<run>/spectra/` (from `templates/submit_cosmokit_pk.sbatch`). The build recipe and usage are at the top of it. The script has not yet been run on Setonix, so test it first on the 512^3 z=4 snapshot with one node; the result should match the existing `.pk` files to round-off if the options agree.

```bash
sbatch --nodes=1 --time=00:30:00 \
  --export=ALL,INPUT=<snapshot_0125.hdf5>,NMESH=1024,OUT=pk_test_N512 \
  submit_cosmokit_pk.sbatch
```

## Choices

- CIC assignment with the window deconvolved, and a mesh equal to the particle grid.
- No shot-noise subtraction. Do not subtract it for initial conditions or other lattice loads, where it drives the spectrum negative (see `ics/README.md`).
- The box size is read from the snapshot header, which for SWIFT is in Mpc and not Mpc/h, so k comes out in 1/Mpc. Pass `BOXSIZE` to override it, and use the same convention for every box.

## In the workflow

The Snakemake workflow measures the spectra itself. The `pk_snapshot` rule submits this script once per snapshot (the `spectra` section of `workflow/config.yaml` sets `enabled`, `every`, the nodes, the time and the mesh), and writes `spectra/pk_NNNN.pk` and `spectra/pk_NNNN.pk.vel` in the run directory. A chunk is pruned only after the spectra of its snapshots exist, because the snapshot is deleted afterwards. If a spectrum job fails, the workflow stops with the snapshots still on disk, and running it again resumes. Spectra jobs run side by side up to `max_parallel_jobs`.

Plots of the spectra for a run go in `runs/<box>/figures/`; the `.pk` files are regenerated and are not tracked by git, but the archive step copies `spectra/` to Acacia.

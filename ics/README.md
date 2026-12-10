# Initial conditions

The initial conditions are generated with monofonIC, built from the monofonIC repository (record the commit you use). `templates/monofonIC.conf` is the configuration, made from the one used for the 512^3 box, and `setup_run.py` writes it with the grid, box, redshift, cosmology and seed from the run YAML. Omega_L is set to 1 - Omega_m; the 512^3 file had 0.6789, which is not flat. The submission script is `templates/submit_monofonIC.sbatch`.

## What the configuration sets

- 512^3 grid, one particle per cell, 50 Mpc/h box, starting at z=99.
- Third-order Lagrangian perturbation theory (`LPTorder = 3`).
- Simple-cubic lattice particle load (`ParticleLoad = sc`), no baryons, no phase fixing or inversion.
- Transfer function from CLASS at z=0, back-scaled to z=99.
- Random phases from the NGENIC generator with `seed = 12345`.
- Cosmology: Omega_m = 0.3121, Omega_b = 0.0491, H0 = 67.51, n_s = 0.9653, sigma_8 = 0.815.
- Output in the SWIFT HDF5 format with 64-bit IDs, written with 8 threads.

Because the load is a lattice, the initial density field has no Poisson noise, so do not subtract shot noise when measuring its power spectrum with cosmokit: the subtraction drives most bins negative. Without it the spectrum agrees with linear theory from CAMB at the starting redshift.

## Things to check

- `Omega_L = 0.6789` in this file. Together with Omega_m = 0.3121 that sums to 0.9910, not 1. The SWIFT parameter files use `Omega_lambda = 0.6879`, which is what a flat universe needs. The comment in the monofonIC example says flatness is assumed, so it may be ignored, but it is worth confirming whether monofonIC uses it and correcting the file if it is a typo. The effect would come through the growth factor used to back-scale from z=0 to z=99. The IC power spectra match linear theory, so any effect is likely small, but it has not been measured.

## Not yet in the repository

- The configurations used for the 128^3 and 2048^3 boxes. They are presumably this file with a different `GridRes` and output name, but that has not been checked.
- The Slurm script used to run monofonIC.
- The conversion or renaming steps, if any, between monofonIC output and the `L50_N*_swift.hdf5` files SWIFT reads.

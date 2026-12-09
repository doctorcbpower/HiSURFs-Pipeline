# Initial conditions

The initial conditions are generated with monofonIC, installed on Setonix in `~/software/monofonIC` (commit: TODO). `monofonIC_L50_N512.conf` is the configuration used for the 512^3 box. It was copied from Setonix as it stands; the only change is that a trailing shell prompt was removed from the end of the file.

## What the configuration sets

- 512^3 grid, one particle per cell, 50 Mpc/h box, starting at z=99.
- Third-order Lagrangian perturbation theory (`LPTorder = 3`).
- Simple-cubic lattice particle load (`ParticleLoad = sc`), no baryons, no phase fixing or inversion.
- Transfer function from CLASS at z=0, back-scaled to z=99.
- Random phases from the NGENIC generator with `seed = 12345`.
- Cosmology: Omega_m = 0.3121, Omega_b = 0.0491, H0 = 67.51, n_s = 0.9653, sigma_8 = 0.815.
- Output in the SWIFT HDF5 format with 64-bit IDs, written with 8 threads.

Because the load is a lattice, the initial density field has no Poisson noise. The power spectra of the L50_N128 and L50_N512 initial conditions, measured with cosmokit, are in `runs/comparison_N128_N512/ic_power_spectra/`. Those two files were measured with the shot-noise subtraction switched on, which is wrong for a lattice load: most of their bins are negative. Adding back the subtracted term, box volume divided by the particle number, gives the unsubtracted spectrum, and that agrees with linear theory from CAMB at z=99 (`analysis/exploratory/pk.py`, figure `runs/comparison_N128_N512/exploratory/ic_pk_check.png`). Re-measure without the subtraction if these files are used again.

## Things to check

- `Omega_L = 0.6789` in this file. Together with Omega_m = 0.3121 that sums to 0.9910, not 1. The SWIFT parameter files use `Omega_lambda = 0.6879`, which is what a flat universe needs. The comment in the monofonIC example says flatness is assumed, so it may be ignored, but it is worth confirming whether monofonIC uses it and correcting the file if it is a typo. The effect would come through the growth factor used to back-scale from z=0 to z=99. The IC power spectra match linear theory, so any effect is likely small, but it has not been measured.
- The output filename in the file points at `/scratch/pawsey1164/cpower/L50_N2048/ICs/ics_swift.hdf5`, while the file SWIFT read for the 512^3 run was `L50_N512_swift.hdf5` in that folder (see `runs/L50_N512/swift_parameters_as_run.txt`). The file was therefore renamed or the configuration edited between generation and use.

## Not yet in the repository

- The configurations used for the 128^3 and 2048^3 boxes. They are presumably this file with a different `GridRes` and output name, but that has not been checked.
- The Slurm script used to run monofonIC.
- The conversion or renaming steps, if any, between monofonIC output and the `L50_N*_swift.hdf5` files SWIFT reads.

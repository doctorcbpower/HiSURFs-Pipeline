# L50_N128

A 128^3 dark-matter-only run of the 50 Mpc/h box. It was a quick test of the whole chain: initial conditions, SWIFT with inline FoF, and HBT-HERONS.

## Setup

- Box 50 Mpc/h (74.0631 Mpc), 128^3 particles, particle mass 5.16e9 M_sun/h.
- SURFS cosmology: h=0.6751, Omega_m=0.3121, Omega_b=0.0491, n_s=0.9653, sigma_8=0.815.
- Initial conditions from monofonIC at z=99, read from `./ICs/L50_N128_swift.hdf5`. The configuration for this box is not yet in `ics/`.
- 126 outputs from z=30 to z=4 (`output_list.txt`, identical to the N512 and N2048 lists), with FoF at every output (linking length 0.2, at least 20 particles).
- Gravity: comoving Plummer softening 0.015625 Mpc (0.01055 Mpc/h), kept comoving throughout; particle-mesh grid of 256, not distributed; `eta=0.025`, `theta_cr=0.7`, `dt_max=1e-2`.
- Restart files every 5 hours; no run-time limit set.

The parameters SWIFT recorded are in `swift_parameters_as_run.txt`. The HBT-HERONS parameters are in `hbt_Parameters.log`.

## Software

- SWIFT 2026.04, git revision v2026.04-240-gaeb96379 (2026-11-27), built with GCC 14.3.0, Cray MPICH 9.1.0.794, parallel HDF5 1.14.3, FFTW 3.3.10.11, GSL 2.8, METIS 5.1.0 and ParMETIS 4.0.3, for AMD Zen 3. No jemalloc. Full details are at the end of `swift_parameters_as_run.txt`.
- HBT-HERONS 1.16.1 (MPI build). Commit: TODO. Tracer particle type 1 only, 20 particles minimum for a subhalo, outputs 0 to 125.

## Cost

- 2 MPI ranks with 64 threads each, so one node.
- 963 steps in 0.12 hours of step time. 513 of them update every particle and account for 90% of the time, at a median of 0.7 s each.
- HBT-HERONS timings: TODO.

## Notes

- The HBT parameter log lists `/scratch/pawsey1164/cpower/L50_N2048/snapshots` and `.../hbt` as its paths, so this test appears to have been run from the L50_N2048 directory.
- Data: local copy of the z=4 snapshot, FoF catalogue and HBT catalogues for outputs 0 to 125. Acacia location: TODO.

## Results

At z=4 the largest FoF group has 3.09e12 M_sun/h. HBT-HERONS finds its first resolved central subhalo (at least 20 bound particles) at z of about 10.5, and 1389 centrals and 126 satellites at z=4. The comparison with L50_N512 is in `runs/comparison_N128_N512/README.md`.

# L50_N512

A 512^3 dark-matter-only run of the 50 Mpc/h box, at 1/64 of the particle number planned for L50_N2048. It was used to check the whole pipeline, in particular the Snakemake workflow that runs HBT-HERONS in chunks and prunes snapshots while SWIFT is still running, and to measure the cost that the 2048^3 run will have.

## Setup

- Box 50 Mpc/h (74.0631 Mpc), 512^3 particles, particle mass 8.07e7 M_sun/h.
- SURFS cosmology as for L50_N128. Initial conditions from monofonIC (`ics/monofonIC_L50_N512.conf`, seed 12345; the L50_N128 haloes coincide in position with these, so that box shares the large-scale phases), read from `/scratch/pawsey1164/cpower/L50_N2048/ICs/L50_N512_swift.hdf5`.
- 126 outputs from z=30 to z=4 (`output_list.txt`, made by `swift/make_output_list.py`: 10 Myr spacing to z=6, then 15 Myr), FoF at every output.
- Gravity: comoving Plummer softening 0.0057861 Mpc (0.003906 Mpc/h, 1/25 of the mean particle spacing), kept comoving throughout; distributed particle-mesh grid of 1024; `eta=0.025`, `theta_cr=0.7`, `dt_max=1e-2`.
- Restart files every 6 hours; run stops cleanly after 23 hours so that it can be continued.

The parameters SWIFT recorded are in `swift_parameters_as_run.txt`, which is the record of what actually ran. An earlier hand-written `L50_N512.yml` that was kept here had a mesh of 512 where the run used 1024, so it was removed as stale; the parameter file used by the job lives in the run directory on scratch, and `submit_L50N512.sbatch` expects it there as `L50_N512.yml`.

## Software

As for L50_N128: SWIFT 2026.04 (v2026.04-240-gaeb96379), GCC 14.3.0, Cray MPICH 9.1.0.794, parallel HDF5 1.14.3, no jemalloc. HBT-HERONS 1.16.1; its configuration is `hbt_L50N512.conf`, and the chunk size and snapshot-keeping rules are in `workflow/config.yaml`.

## Cost

- 4 MPI ranks with 64 threads each, so two nodes, and four files per snapshot.
- 1598 steps in 6.47 hours of step time. The 513 steps that update every particle make up 92% of it, at a median of 41 s each, about 72 core-microseconds per particle per full step.
- Extrapolating by particle number, the 2048^3 run on 32 nodes would need about 160 s per full step, so roughly 23 hours for the 513 full steps. This is an estimate and has not been tested. A larger `dt_max` could reduce the number of steps; test its accuracy on a smaller box first.

## Workflow

HBT-HERONS runs on five outputs at a time, one node with 2 ranks of 64 threads, and the chunks run in order because each builds on the previous one. After each chunk the full snapshots whose index is not a multiple of ten are deleted, once their HBT and FoF catalogues are confirmed to exist. The final snapshot is also kept. Problems met and fixed on the way are listed in `workflow/NOTES.md`.

The workflow reached its time limit before pruning had caught up, leaving several snapshots on scratch. Which ones: TODO.

## Notes

- The snapshot metadata records `L50_N2048` as the directory holding the initial conditions, so this test was run from the 2048^3 directory tree. The Snakemake files assumed `L50_N512`.
- Data: local copy of the z=4 snapshot, FoF catalogue and HBT catalogues for outputs 0 to 125. Acacia location: TODO.

## Results

At z=4 there are 187,296 FoF groups, the largest with 2.90e12 M_sun/h. HBT-HERONS finds 172,989 centrals and 33,137 satellites with at least 20 bound particles, and its first resolved central appears at z of about 18. The full comparison with L50_N128 is in `runs/comparison_N128_N512/README.md`.

## Open

- Run HBT-HERONS on outputs 0 to 9 without chunking and compare with the chunked catalogues.
- Confirm that a dry run of the pruning step lists only the snapshots intended, then run it for real.

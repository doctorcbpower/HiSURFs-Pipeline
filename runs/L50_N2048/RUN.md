# L50_N2048

The target run: 2048^3 dark-matter particles in a 50 Mpc/h box, with fine snapshots from z=30 to z=4, for the merger trees used by the Shark high-redshift paper. Not yet run. This folder holds drafts only.

## Planned setup

- Particle mass 1.26e6 M_sun/h, comoving Plummer softening 0.0014516 Mpc (1/25 of the mean spacing), as in `L50_N2048.yml`.
- Mesh size needs a decision. The 128^3 and 512^3 runs used a gravity mesh of twice the particle grid (256 and 1024), whereas this draft has `mesh_side_length: 2048`, equal to the grid. Choosing between 2048 and 4096 changes both the cost and the accuracy of the long-range force, and the comment in the file only says "see notes".
- Same cosmology, output list (126 outputs) and FoF settings as the smaller boxes.
- `submit_L50N2048.sbatch` requests 32 nodes with 2 ranks per node. The node count is a guess from memory use.
- HBT-HERONS: `hbt_L50N2048.conf` and `submit_hbt_L50N2048.sbatch`. For the workflow, the chunked submission script in `workflow/` is the one to adapt.

## Before running

- Generate the 2048^3 initial conditions. The monofonIC link step has been failing; the cause is not yet understood.
- Rebuild SWIFT with jemalloc.
- Decide on `dt_max`. About 23 hours is the estimate for the 513 full steps at the current `dt_max=1e-2` on 32 nodes (see `runs/L50_N512/RUN.md`). Test a larger value on a smaller box first.
- Make the Snakemake driver resubmit itself, since the run will outlast one wall-time limit.
- Check scratch space: the retained snapshots should come to a few terabytes, but that is a scaling estimate from the 512^3 snapshot size.
- Push retained snapshots and FoF catalogues to Acacia as chunks complete, using `rclone copy`, and verify before deleting anything from scratch.

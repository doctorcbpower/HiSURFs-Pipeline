# Analysis scripts

These scripts make the N128 against N512 comparison at z=4 (output 125). They read the data from the folder named in the environment variable `HISURFS_DATA` and write figures into the current directory.

Expected layout of `$HISURFS_DATA`:

```
N128/  N512/          fof_output_0125.hdf5, snap_0125/, hbt/NNN/, L50_N*_snap_0125.pk, L50_N*_snap_0125.pk.vel
hbt_compare/          small files written by the data_prep scripts
```

The `.pk` files are cosmokit measurements of the z=4 snapshots (https://github.com/doctorcbpower/cosmokit): CIC assignment, deconvolved, mesh equal to the particle grid, no shot-noise subtraction. The exact command: TODO.

## Order

1. The HBT-HERONS catalogues are read directly by the figure scripts through AnalysisTools (`analysistools.haloio_swifthbt.read_swifthbt`; install it with `pip install -e .` from the AnalysisTools repository). Set `HISURFS_DATA` to the folder containing `<run>/hbt/125/`.
2. `data_prep/proj.py` streams the z=4 snapshots in chunks and writes the 1024 x 1024 projected particle counts used for the maps. The N512 snapshot is 8 GB; the script never holds more than a few million particles at once.
3. The figure scripts, which need numpy, scipy, h5py and matplotlib, plus astropy and hmf for figure 1 and camb for figure 4:

- `fig1_mass_functions.py`: FoF mass functions against hmf, and the HBT host-total and central-only mass functions.
- `fig2_vmax_rmax.py`: Vmax against Rmax, with lines of constant mean density inside Rmax.
- `fig3_matched_properties.py`: matches each N512 central to its N128 counterpart by position and compares structural properties, also against host mass (`fig3b_ratio_vs_mass.png`).
- `fig4_power_spectra.py`: matter and velocity power spectra against linear theory and halofit from CAMB.
- `fig5_projections.py`: projected density maps with the 20 most massive haloes circled at the virial radius (Bryan and Norman 1998, computed from the host-total bound mass).

- `fig6_ic_spectra_N512_N2048.py` and `fig7_ic_velocity_spectra_N512_N2048.py`: initial-condition power spectra and velocity spectra of L50_N512 against L50_N2048. Their default data paths are on your Mac; pass the options to point elsewhere.

Plots for a single run go in `runs/<box>/figures/`; plots that compare two runs go in `runs/comparison_<A>_<B>/figures/`.

`common.py` holds the run constants (softening lengths, particle masses) and a thin adapter that calls the AnalysisTools reader and adds the per-subhalo host-total mass and satellite count.

## Choices worth knowing about

- Subhaloes are those HBT-HERONS reports (at least 20 bound particles). Host mass is the sum of the bound masses of a host's central and satellites.
- Matching uses the most-bound-particle position (nearest central within 0.3 Mpc/h and host mass within a factor of 2.5), keeping the closest N512 halo for each N128 halo. 647 of 668 N512 centrals above 1.5e11 M_sun/h matched.
- The specific angular momentum is in HBT's internal units; only ratios between the two runs are used.
- The maps use nearest-grid-point counts on a 1024 grid, smoothed with a Gaussian of 1.2 pixels, over the full box depth. The texture in the N128 map is the particle lattice.

## exploratory/

Earlier scripts, kept because the figures in `runs/comparison_N128_N512/exploratory/` came from them. They are superseded by the scripts above but still run against the same data layout. `pk.py` shows how the initial-condition spectra were corrected for the shot-noise subtraction. Their inputs come from `hbt_summary.py`, `match_dump.py`, `match_dump2.py` and `vmax_dump.py`, which also need the HBT catalogues. `vmax_dump.py` has the output index set in the script; edit it for another output.

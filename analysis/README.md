# Analysis scripts

- `fig6_ic_spectra_N512_N2048.py` and `fig7_ic_velocity_spectra_N512_N2048.py`: initial-condition power spectra and velocity spectra of L50_N512 against L50_N2048. Their default data paths are on your Mac; pass the options to point elsewhere. Figures go to `runs/comparison_N512_N2048/figures/`.
- `exploratory/faH_expected.py`: the expected velocity-spectrum normalisation used in figure 7.

Plots for a single run go in `runs/<box>/figures/`; plots that compare two runs go in `runs/comparison_<A>_<B>/figures/`.

To read HBT-HERONS catalogues in new scripts use AnalysisTools (`analysistools.haloio_swifthbt.read_swifthbt`, or `HaloTools().read_catalogue(path, "SWIFT_HBT")`); install it with `pip install -e .` from the AnalysisTools repository. Halo-finder plots, mass functions and projections for a run belong with the AnalysisTools tools rather than here. The earlier N128 against N512 scripts (figures 1 to 5) were removed; they are in the git history before the commit that removed them.

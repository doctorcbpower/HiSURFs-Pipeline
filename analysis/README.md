# Analysis scripts

- `render_frames.ipynb`: colours the grids written by imbas_renderer and makes frames and a movie (`render/README.md`).
- `exploratory/faH_expected.py`: the expected velocity-spectrum normalisation for velocity power spectra.

Scripts for particular runs (such as the initial-condition spectrum comparison of two boxes) live with the records of those runs, not here.

To read HBT-HERONS catalogues in new scripts use AnalysisTools (`analysistools.haloio_swifthbt.read_swifthbt`, or `HaloTools().read_catalogue(path, "SWIFT_HBT")`); install it with `pip install -e .` from the AnalysisTools repository. Halo-finder plots, mass functions and projections for a run belong with the AnalysisTools tools rather than here. The earlier N128 against N512 scripts (figures 1 to 5) were removed; they are in the git history before the commit that removed them.

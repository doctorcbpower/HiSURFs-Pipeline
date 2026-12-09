# Merger trees (dhalos_trees)

This step converts the HBT-HERONS catalogues into the DHalo merger trees that the semi-analytic model reads. It is not yet part of the Snakemake workflow, and the build and run have not been done in this repository (TODO).

## Inputs and outputs

- Inputs: `hbt/NNN/SubSnap_NNN.*.hdf5`, and `redshift_list.txt` made from `output_list.txt` (see `swift/README.md`).
- Outputs: `trees/tree.0.hdf5` to `trees/tree.<ntreefile-1>.hdf5` in the run directory.

## Parameters

`setup_run.py` writes `params_trees.txt` (from `templates/params_trees.txt`, with the box size, cosmology and last output filled in) and `submit_trees.sbatch` into the run directory. The script runs

```bash
srun -n <ranks> <path to>/build_trees params_trees.txt     # TODO: confirm the command line and the parallel layout
```

from the run directory, because the paths in the parameter file are relative to it.

With HBT input the settings that belong to `find_descendants` do nothing, and the particle-tracing settings matter only if orphan particles are wanted. The build instructions are in `docs/HOWTO.md`, section 5.

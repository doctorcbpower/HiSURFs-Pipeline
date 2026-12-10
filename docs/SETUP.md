# Setting up

This repository is the infrastructure for running a dark-matter-only N-body simulation and its halo and merger-tree analysis on a Slurm cluster. It holds templates and a Snakemake workflow, not machine settings: those go in a site file that stays outside the repository. Your own machine may need different modules, node layouts and build options from those of the author's, so treat the defaults here as a starting point.

## What you need

| Step | Program | What this repository expects |
|---|---|---|
| Initial conditions | monofonIC (MPI build) | `ics/README.md` |
| N-body run with inline friends-of-friends | SWIFT, with MPI, parallel HDF5, METIS or ParMETIS, FOF | `swift/README.md` |
| Subhaloes | HBT-HERONS | `hbt/README.md` |
| Merger trees | dhalos_trees | `trees/README.md` |
| Power spectra | cosmokit (MPI + OpenMP) | `spectra/README.md` |
| Images and movies | imbas_renderer | `render/README.md` |
| Workflow | Python with Snakemake and PyYAML | below |

Build each as its own documentation says, with the modules you will also load in the job scripts: a program built with one set of modules and run with another often fails at load time.

## Python environment

The workflow needs Snakemake and PyYAML. It does not use Snakemake's Slurm executor: each rule submits its own job with `sbatch --wait` and judges the result from `sacct`, and `workflow/run_snakemake.sbatch` is a one-core driver that keeps calling Snakemake while the simulation writes new snapshots. `workflow/NOTES.md` records the problems met and their fixes.

## Site file

Everything specific to your machine is in one YAML file that is not committed: Slurm account and partition, scratch directory, node layout (ranks per node, threads per rank), the module list of each step, the paths of the executables and the archive remote. Copy `site.example.yaml` and fill it in. `setup_run.py` looks for it in this order: `--site`, `$HISURFS_SITE`, `site.yaml` beside the script, `~/.config/hisurfs/site.yaml`. `--site` and `$HISURFS_SITE` accept a file, a directory containing `site.yaml`, or a name, which means `~/.config/hisurfs/<name>/site.yaml`, so several machines can sit side by side. A value in the run YAML wins over the site file.

## Making and running a run

```bash
python3 setup_run.py my_run.yaml --dry-run     # list what would be written
python3 setup_run.py my_run.yaml               # write <scratch_dir>/<name>/
```

Then follow `STEPS.md` in the run directory. The order is initial conditions, SWIFT, the workflow (HBT-HERONS, power spectra, rendering, pruning, archiving), and the merger trees.

## Keeping records of your runs

Keep what ran (the run YAML, the `swift_parameters_as_run.txt` that SWIFT writes, notes and figures) with your site file, in a repository of your own. The scripts here do not assume a place for it.

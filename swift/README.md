# SWIFT

This step evolves the initial conditions with SWIFT, dark matter only, writing distributed snapshots at the times in `output_list.txt` and running friends-of-friends inline at every output.

## Output times

`setup_run.py` makes the output list itself, with the cadence set in the run YAML. `make_output_list.py` (the same code, runnable alone) writes `output_list.txt` and `redshift_list.txt`: one header line (`# Redshift`) and 126 redshifts from z=30 to z=4, spaced uniformly in cosmic time (10 Myr to z=6, then 15 Myr), with the intervals before z=6 and z=4 shortened so that both are hit exactly.

```bash
python3 swift/make_output_list.py      # writes output_list.txt in the current directory
```

The lists for the four boxes are identical. The redshift list that the tree code reads is made from it: `awk 'NR > 1 { print NR-2, $1 }' output_list.txt > redshift_list.txt`.

## Running

`setup_run.py` writes the parameter file and `submit_swift.sbatch` into the run directory (from `templates/swift.yml` and `templates/submit_swift.sbatch`). Run from the run directory on scratch, which must hold the parameter file, `ICs/` and `output_list.txt`.

```bash
sbatch submit_swift.sbatch
sbatch --dependency=afterany:<jobid> submit_swift.sbatch    # continue after a time-limited job
```

The script restarts from `restart/*.rst` if they exist. SWIFT stops cleanly before the wall time (`Restarts:max_run_time`) and the script creates `swift_done` when the run reaches `a_end`, which the workflow waits for.

## Things to know

- The record of what ran is the `swift_parameters_as_run.txt` that SWIFT writes; keep it with your records of the run.
- Keep the first lines of each log. The banner records the version, revision and configure options.
- Softening is 1/25 of the mean particle spacing, comoving throughout; the gravity mesh is twice the particle grid.
- Build SWIFT with MPI, parallel HDF5, FOF, METIS or ParMETIS and the mesh gravity solver (`docs/SETUP.md`). The performance of a finished run is measured with `workflow/tools/perf_report.py`.

# HOWTO: from SWIFT build to merger trees on Setonix

This note takes a dark-matter-only run from a clean Setonix account to merger trees, power spectra and archived products. It describes the pipeline as it is in this repository and says where each piece lives. The worked example is L50_N512; L50_N2048 follows the same steps with the changes listed in `runs/L50_N2048/RUN.md`.

Statements about what has been run come from the `RUN.md` files and `workflow/NOTES.md`. Anything marked TODO or "not tested" has not been run on Setonix.

## Contents

1. Layout
2. Environment
3. Building SWIFT
4. Building HBT-HERONS
5. Building dhalos_trees
6. Building cosmokit
7. Python and Snakemake
8. Running a box
9. Helper scripts
10. Checks before the 2048^3 run
11. Open items

## 1. Layout

The repository holds configuration, scripts and records. Data live on scratch and are not in git (see `.gitignore`).

```
repository                              run directory on scratch
ics/        monofonIC configuration     /scratch/pawsey1164/cpower/L50_N512/
swift/      output list, SWIFT notes      L50_N512.yml, output_list.txt, ICs/
hbt/        HBT config template, notes    snapshots/snap_NNNN/snap_NNNN.hdf5
trees/      dhalos_trees template         fof_output_NNNN.hdf5
spectra/    cosmokit script               hbt/NNN/SubSnap_NNN.*.hdf5
workflow/   Snakemake workflow, tools/    trees/  (dhalos_trees output, TODO)
analysis/   figure scripts                workflow/  (copy of workflow/)
runs/       per-box config, RUN.md,       restart/  logs/  timesteps.txt
            figures/, comparisons
docs/       this note
```

Software is installed under `$MYSOFTWARE` (`/software/projects/pawsey1164/<user>`) or `~/software`. The current scripts expect SWIFT at `/scratch/pawsey1164/cpower/L50_N2048/swift_mpi`, HBT-HERONS at `~/Codes/HBT-HERONS/build/HBT`, cosmokit at `~/software/cosmokit/build-mpi/cosmokit` and Python in `~/software/myenv_3.11`. Pick one convention for the 2048^3 run and set the `EXEC`, `COSMOKIT` and `WORKDIR` variables in the scripts to match.

## 2. Environment

The submission scripts load the same modules, and every build must use them too, otherwise the executables will not run under the job's environment.

```bash
module load PrgEnv-gnu cray-hdf5-parallel cray-fftw gsl/2.8
```

SWIFT is also linked against METIS and ParMETIS, which are not in a module. The submission scripts add them to `LD_LIBRARY_PATH` explicitly (see `runs/L50_N512/submit_L50N512.sbatch`).

## 3. Building SWIFT

```bash
module load PrgEnv-gnu cray-hdf5-parallel cray-fftw gsl/2.8
git clone https://github.com/SWIFTSIM/SWIFT.git && cd SWIFT
./autogen.sh
./configure CC=cc MPICC=cc --enable-mpi --enable-parallel-hdf5 \
    --with-hdf5=$HDF5_DIR/bin/h5pcc --enable-mpi-mesh-gravity \
    --with-fftw=$FFTW_ROOT --enable-fof --with-gsl=$GSL_ROOT \
    --with-parmetis=<ParMETIS prefix> --with-metis=<METIS prefix> \
    --with-jemalloc=<jemalloc prefix> --with-lustreapi --with-gcc-arch=znver3
make -j 16
```

The options, in the order they appear:

- MPI and parallel HDF5 are needed for multi-node runs and for distributed snapshots.
- The MPI mesh option provides the distributed gravity mesh that `distributed_mesh: 1` asks for.
- `--enable-fof` provides friends-of-friends at every output.
- GSL is required, and METIS and ParMETIS are what `usemetis: 1` in the parameter file relies on.
- jemalloc is optional. There is no jemalloc module on Setonix, so build it into a prefix of your own with `./configure --prefix=... && make install`.
- `znver3` tunes for the Milan CPUs.

After configuring, check `config.log` and the summary that `configure` prints, to confirm that GSL and METIS were found. Every run needs the build recorded with it. The banner at the top of each log gives the version, revision and configure options, so keep it, and keep the `swift_parameters_as_run.txt` that SWIFT writes in `runs/<box>/`, since it is the record of what actually ran.

The records for the existing builds disagree, and the build for the 2048^3 run needs settling:

- The L50_N128 and L50_N512 `RUN.md` files record GCC 14.3.0, METIS 5.1.0, ParMETIS 4.0.3 and no jemalloc.
- The banner of the run started on 3 December 2026 shows jemalloc set, an HDF5 under `gnu/12.3`, and empty `--with-gsl=`, `--with-parmetis=` and `--with-metis=`. Either that is a second build or those variables were empty at configure time.

## 4. Building HBT-HERONS

```bash
module load PrgEnv-gnu cray-hdf5-parallel cmake
git clone https://github.com/SWIFTSIM/HBT-HERONS.git && cd HBT-HERONS
mkdir build && cd build          # build outside the source tree so the version tracking stays clean
cmake -DHBT_DM_ONLY=On ../
make -j 8
```

The requirements are a C++ compiler with OpenMP, CMake 3.12 or newer, HDF5 and MPI. `HBT_DM_ONLY` is needed for these snapshots, `HBT_INT8` (default on) keeps 8-byte integers, and `HBT_REAL8` (default off) would double the memory for double precision. The record of the version used is HBT-HERONS 1.16.1; the commit is TODO in `runs/L50_N128/RUN.md`, so note it when you rebuild.

The configuration for L50_N512 is `runs/L50_N512/hbt_L50N512.conf`. The settings that matter for SWIFT output:

- `SnapshotPath` and `HaloPath` are the same directory, because the FoF group IDs are inside the snapshots.
- `SnapshotDirBase snap` is needed because distributed output goes into one directory per snapshot.
- `SnapshotFormat swiftsim` and `GroupFileFormat swiftsim_particle_index`.
- `TracerParticleTypes 1`, `MinNumPartOfSub 20` and `MinNumTracerPartOfSub 20` for dark matter only.
- `MinSnapshotIndex 0` and `MaxSnapshotIndex 125`, which must agree with `max_index` in `workflow/config.yaml`.

HBT-HERONS is run as `HBT <config> <start> <end>`, with 2 MPI ranks per node and 64 OpenMP threads each (`workflow/submit_hbt_chunk.sbatch`). The ranks must not be pinned to fewer cores than there are threads. HBT builds each catalogue on the previous one, so outputs must be run in order, and when restarting from an earlier output the later catalogues must be deleted first, otherwise the tracks mix and the trees are invalid.

## 5. Building dhalos_trees

This provides `build_trees`, which converts the HBT-HERONS catalogues into the DHalo trees the semi-analytic model reads. It is not yet part of the repository or the workflow. I could not find a public repository for it, so the steps below give the shape only.

```bash
module load PrgEnv-gnu cray-hdf5-parallel
# TODO: obtain dhalos_trees, edit its Makefile for Setonix (Fortran MPI wrapper, parallel HDF5)
cd dhalos_trees && make
ls build_trees
```

The redshift list it reads is made from the SWIFT output list, which has one header line:

```bash
awk 'NR > 1 { print NR-2, $1 }' output_list.txt > redshift_list.txt
```

and the parameter file for HBT input sets:

```
basedir = /scratch/pawsey1164/cpower/L50_N512/
subhalo_catalogue_path = hbt/XXX/SubSnap_XXX
subhalo_ids_path       = hbt/XXX/SubSnap_XXX
subhalo_format = HBT
ifirst = 0
ilast  = 125
snapnum_file = none
lbox = 50
omega0 = 0.3121
lambda0 = 0.6879
h0 = 0.6751
omegab = 0.0491
descendants_format = none
descendants_path   = none
zfile = redshift_list.txt
mfrac = 0.75
rfactor = 1.0
remerge = .true.
interpolate = .true.
separate_branches = .true.
treedir = ./trees/
ntreefile = 64
tree_basename = tree
```

`XXX` is replaced by the zero-padded snapshot number. With HBT input the settings belonging to `find_descendants` (`nlink_*`, `flink`, `nsteptrace`, `n_files_*`, `id_size`, `float_size`) do nothing. `snapshot_names` and `snapshot_format` are only for type 2 Galform galaxies and can be ignored. `nproc_io = 128` exceeds `ntreefile = 64`, which is harmless. The `trace_particles` settings matter only if you want orphan particle information. TODO: say whether you do.

## 6. Building cosmokit

cosmokit measures the power spectra (https://github.com/doctorcbpower/cosmokit). It is OpenMP within a node and MPI across nodes, with an x-slab decomposition, so the number of ranks cannot exceed the mesh size. The build recipe is at the top of `spectra/submit_cosmokit_pk.sbatch`:

```bash
module load PrgEnv-gnu cray-fftw cray-hdf5-parallel
cd ~/software/cosmokit
make SYSTEM=setonix MPI=1 info     # shows what it will use and names missing libraries
make SYSTEM=setonix MPI=1
make smoke                         # quick check on the sample snapshot
```

That script records that the Setonix configuration has not yet been tried on Setonix, and that the likeliest problem is `fftw3_omp`, which the MPI build links as well as `fftw3_mpi`. The upstream notes say the MPI build was tested on one machine with Open MPI only, and that serial, OpenMP and MPI runs give identical text output, so compare a 1-node run with an OpenMP run before relying on the MPI build.

Test on the 512^3 z=4 snapshot first; the result should match the existing `L50_N512_snap_0125.pk` and `.pk.vel` to round-off if the options are the same. The settings used for those spectra are CIC assignment, window deconvolved, mesh equal to the particle grid and no shot-noise subtraction. Do not subtract shot noise for lattice particle loads, where it drives the spectrum negative (see `ics/README.md`). The box size is read from the snapshot header, which for SWIFT is in Mpc and not Mpc/h, so k comes out in 1/Mpc. Pass `BOXSIZE` to override it, and use the same convention across all boxes.

## 7. Python and Snakemake

Snakemake lives in the virtual environment `~/software/myenv_3.11`.

```bash
source ~/software/myenv_3.11/bin/activate
pip install snakemake pyyaml numpy matplotlib
```

This workflow does not use Snakemake's Slurm executor. The Snakefile submits each HBT chunk with `sbatch --wait` and records it with `sacct`, and `workflow/run_snakemake.sbatch` is a one-core driver that loops, running whatever is ready and sleeping while SWIFT writes more. The design is described at the top of `workflow/Snakefile`, the settings are in `workflow/config.yaml`, and `workflow/NOTES.md` lists the problems met on Setonix and their fixes. The ones that matter when setting it up:

- Start the driver from a fixed `WORKDIR`; two drivers started from different directories give a `LockException`.
- `SLURM_MEM_PER_CPU` is removed for the submission and again before `srun`, otherwise `srun` refuses to start in an exclusive job.
- The parameter file and `output_list.txt` must be in the directory SWIFT starts from.
- A pruning pass with `prune_dry_run: true` still writes its flag, so Snakemake then treats those chunks as done. To prune for real, remove `flags/prune_*.done` first.

## 8. Running a box

1. Initial conditions. Generate them with monofonIC (`ics/README.md`; configuration `ics/monofonIC_L50_N512.conf`). The 2048^3 link step is failing and the cause is not understood, and the `Omega_L = 0.6789` in the configuration needs checking against the flat value 0.6879 used by SWIFT.
2. Output list. `swift/make_output_list.py` writes `output_list.txt` with one header line (`# Redshift`) and 126 redshifts, spaced uniformly in cosmic time: 10 Myr from z=30 to z=6, then 15 Myr to z=4, with the intervals before z=6 and z=4 shortened so that both are hit exactly. The 128^3, 512^3 and 2048^3 lists are identical.
3. SWIFT. From the run directory, `sbatch submit_L50N512.sbatch` (2 nodes, 2 ranks per node with 64 threads). It restarts from `restart/*.rst` if they exist, and the parameter file sets a stop after 23 hours so a run can be continued with `sbatch --dependency=afterany:<jobid>`. When the run finishes cleanly it creates `swift_done`, which the workflow waits for before it analyses the last chunk. The L50_N512 run took 1598 steps in 6.47 hours of step time; the 513 full steps are 92% of that.
4. HBT-HERONS and pruning. Copy `workflow/` into the run directory, set `run_dir` in `config.yaml` and `prune_dry_run: true`, check with `snakemake -n`, then `sbatch run_snakemake.sbatch`. HBT runs on five outputs at a time on one node, in order; after each chunk the snapshots not being kept are deleted (every tenth and the last are kept), once their HBT and FoF catalogues are confirmed to exist.
5. Merger trees. Run `build_trees` on the finished HBT catalogues (section 5; not yet in the workflow).
6. Power spectra. Run cosmokit on the snapshots you keep with `spectra/submit_cosmokit_pk.sbatch`. Since the workflow deletes snapshots that are not kept, spectra for every output need to be measured before pruning, which means a cosmokit rule in the workflow ahead of the prune rule. TODO: decide whether you want spectra at every output or only at the kept ones.
7. Images. `analysis/data_prep/proj.py` makes nearest-grid-point projections of the z=4 snapshot, and `analysis/fig5_projections.py` draws them. imbas_renderer (https://github.com/doctorcbpower/imbas_renderer) is the intended per-snapshot renderer, and its build and command are TODO because I could not read its page.
8. Archive to Acacia. Use `workflow/tools/archive_and_clean.py` (next section) once the workflow has finished.

## 9. Helper scripts

Both are in `workflow/tools/` and need Python 3 with NumPy and Matplotlib. I tested them on synthetic data only, so use a dry run first.

### archive_and_clean.py

This copies the keep-list to Acacia and finds any snapshots the workflow left on scratch, which is the open item for L50_N512. It is a dry run unless `--execute` is given.

```bash
python3 workflow/tools/archive_and_clean.py --run-dir /scratch/pawsey1164/cpower/L50_N512 \
    --remote pawsey1164:TODO-bucket/L50_N512 --max-index 125
```

It works in four steps and stops at the first failure: verify that every FoF and HBT catalogue and every kept snapshot exists; `rclone copy --checksum` of the keep-list; `rclone check --one-way`; and, only with `--prune`, removal of leftover snapshots whose HBT and FoF files exist. The keep-list is every FoF catalogue, all of `hbt/`, the tenth snapshots and the last, and the parameter, timestep and log files. The dry run prints the leftover snapshots, which answers which ones remain on scratch without deleting anything. Fill in the bucket and path in the README once the transfers are verified.

### perf_report.py

```bash
python3 workflow/tools/perf_report.py timesteps timesteps.txt --output-list output_list.txt
python3 workflow/tools/perf_report.py sacct <jobid> <jobid> ...
```

`timesteps` reads SWIFT's `timesteps.txt` and plots the cost of each step against scale factor, the cumulative cost against redshift and the steps per snapshot interval. It prints the share of time spent in the slowest 1% of steps, which tests the cost estimate in `runs/L50_N512/RUN.md` before the 2048^3 run, and whether a larger `dt_max` would help. The column names are read from the header, which differs between SWIFT versions; if that fails the script accepts `--wall-col` and `--a-col`. `sacct` plots the peak memory per rank (MaxRSS) and elapsed time for each job step. The Snakefile already writes a `sacct` record for each HBT chunk to `logs/hbt_K.log`. TODO: HBT-HERONS timings (the N128 `RUN.md` lists these as TODO), which would need its own log format.

## 10. Checks before the 2048^3 run

- The SWIFT build is settled (GSL, METIS, jemalloc, compiler) and its banner saved.
- The IC path in the parameter file points at the intended file, and the mesh size is decided (`mesh_side_length`: the smaller boxes used twice the particle grid, the 2048^3 draft has 2048).
- `dt_max` is tested on a smaller box.
- The driver resubmits itself, since the run outlasts one wall-time limit.
- Scratch has room for restart dumps (each is about the memory footprint) and for the snapshots kept until archived. Scratch is purged on a 28-day cycle.
- `archive_and_clean.py` has been run as a dry run and its plan read.
- cosmokit has been compared with the existing 512^3 spectra on one node before use at 2048^3.

## 11. Open items

- The Acacia bucket and path for the four boxes (record it in `runs/README.md`).
- The dhalos_trees source, build and a rule for it in the workflow.
- The HBT-HERONS commit, and HBT timings.
- The imbas_renderer build and command.
- Per-snapshot power spectra: whether to add a cosmokit rule before pruning.
- Which SWIFT build each box used (the records differ; section 3).
- A comparison of HBT run in chunks of five outputs against one continuous run, for outputs 0 to 9.
- The `Omega_L` value in the monofonIC configuration (`ics/README.md`).

## Sources

- HBT-HERONS installation: https://hbt-herons.strw.leidenuniv.nl/installation/
- cosmokit: https://github.com/doctorcbpower/cosmokit
- imbas_renderer: https://github.com/doctorcbpower/imbas_renderer (page not read)

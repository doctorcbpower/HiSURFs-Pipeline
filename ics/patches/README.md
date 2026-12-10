# monofonIC patches

## class_mpi_rank0.patch

Made against monofonIC commit `a48a4f2` (28 May 2026), file `src/plugins/transfer_CLASS.cc`.
**Status: written but not yet built or run.** It applies cleanly with `git apply --check`;
the broadcast logic was syntax-checked against mock MPI calls only.

### Why

In the unpatched CLASS plugin every MPI rank runs CLASS itself (each with its own OpenMP
threads) and every rank opens and truncates `input_class_parameters.ini` at the same moment.
On multi-node runs the job appeared to hang at "Computing transfer function via ClassEngine...".
The cause has not been confirmed; this patch removes the obvious suspects.

### What it changes

1. Only rank 0 runs CLASS (z=0 and z=ztarget), reads out the tables, and frees CLASS.
2. The k grid, the eight transfer-function arrays at each redshift, and A_s are broadcast to all ranks.
   Every rank builds identical interpolators, so the physics is unchanged.
3. If CLASS fails on rank 0, a status flag is broadcast so every rank throws, rather than the
   others waiting forever in `MPI_Bcast`.
4. Only rank 0 writes `input_class_parameters.ini`.
5. `class_dofree_` is initialised to false. It was previously uninitialised, which would have
   made `free_class()` in the destructor read garbage on ranks that never ran CLASS.

### Apply and test

    cd <path to your monofonIC checkout>
    git checkout -b class-mpi-rank0
    git apply /path/to/class_mpi_rank0.patch
    # rebuild with MPI enabled

1. Run the existing 512^3 config on 1 rank with the patched build and with the old build.
   The output files should be identical, or differ only at round-off level.
2. Run the same 512^3 config on 2 ranks (1 node), then on 2 nodes. Compare against step 1.
   Comparing particle positions and velocities is a stricter test than P(k).
3. Only then run 2048^3.

If step 1 differs at more than round-off, stop: the patch has changed the physics.

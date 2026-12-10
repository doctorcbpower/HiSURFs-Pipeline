# Rendering (imbas_renderer)

Images and movies of the snapshots, made with imbas_renderer in **layers mode**. In this mode the renderer writes physical grids (no colours): for the dark matter, the projected mass surface density and the mass-weighted log10 velocity dispersion. The colour map, the density limits and the gamma are applied afterwards, on your own machine, in `analysis/render_frames.ipynb`. A different look then costs seconds, not a render, and every frame of a movie can share one colour scale. (The ordinary PNG mode fixes the colours at render time, with limits that are set frame by frame unless `lock_levels` is used.)

## Two modes

Both use the same rule, `render_snapshot` in `workflow/Snakefile`, which submits `submit_imbas_render.sbatch` once per view and snapshot. They differ in when it runs. Set them in the `render` block of `workflow/config.yaml`.

| `render.mode` | When | Use for |
|---|---|---|
| `inrun` | Alongside the simulation, from the same Snakemake driver. A snapshot is not pruned until its grids exist, exactly as for the power spectra. | Movies: every output is rendered before most of them are deleted. |
| `post` | Not part of the default targets. Run `snakemake render_all` after the run (or at any point during it) and it renders every complete snapshot still on disk. | New views of kept snapshots, or runs where you decided late that you want images. |

```bash
cd $RUN/workflow
snakemake -n render_all                  # what would be rendered
snakemake --cores 4 render_all           # run it (or sbatch run_snakemake.sbatch for inrun mode)
```

Only one in `keep_every` snapshots survives pruning, so a post-processing movie covers just those. For a movie of every output use `inrun` mode, or set `keep_every: 1` for the run.

## Views

Each entry of `render.views` is a set of imbas_renderer options passed as `-key value`; lengths are in Mpc, because SWIFT snapshots are. If none is given, `setup_run.py` writes one view of the whole box, a slab 10 Mpc deep, 2048 x 2048 pixels:

```yaml
render:
  views:
    full_box: {xc: 37.03, yc: 37.03, zc: 37.03, lbox: 74.06, depth: 10, image_size: "2048,2048", layer_ngb: 64}
    halo:     {xc: 20.0,  yc: 31.0,  zc: 12.0,  lbox: 2.0,   depth: 2,  image_size: "2048,2048", layer_ngb: 32}
```

Grids go to `<run>/render/<view>/grid_NNNN.hdf5`, with the options used next to each as `grid_NNNN.hdf5.args`. A view that is a fixed box gives a movie in which the large-scale structure grows in place. For a camera path (zooms, rotations) use imbas_renderer's own `-camera` mode and `tools/render_flight.py`; that works on a single snapshot, so it is a separate job from this workflow.

The options that matter most:

- `lbox`, `xc`, `yc`, `zc`: the width and centre of the view. A view wider than half the box includes periodic images, so kernels wrap across the faces.
- `depth`: the thickness of the slab along the line of sight. The full box in projection washes out the web; a few Mpc shows it.
- `layer_ngb`: neighbours for the adaptive smoothing and the dispersion. Fewer is sharper and noisier.
- `image_size`: grid size in pixels. Memory and time grow with it; a 4096 x 4096 full-box slab of a 32-million-particle subset took about 40 s and 2 GB in imbas_renderer's own timings, on a Mac.

Resources for one job are in the `resources.render` block of the run YAML (`cpus`, `mem`, `time`). Layers mode uses one MPI task with OpenMP, so a job is one node.

## Colouring the grids

1. Copy `<run>/render/<view>/` to your machine (rsync or rclone).
2. Open `analysis/render_frames.ipynb` and set `GRID_DIR`.
3. The notebook reads every grid, plots how the density limits drift with redshift, and applies one pair of limits to all frames. Choose the colour map, limits and gamma, write the frames and encode the movie with ffmpeg.

Two styles are provided, as in imbas_renderer's `colour_layers.py`: `density`, a single colour map over surface density, and `composite`, where hue comes from the velocity dispersion and brightness from the surface density.

## Before the first real run

- `executables.imbas_render` must point at the `imbas_renderer` binary you built (`~/software/imbas_renderer/imbas_renderer` in the example).
- The modules in `submit_imbas_render.sbatch` (`hdf5/1.14.5-parallel-api-v112` by default, copied from imbas_renderer's `scripts/setonix/env.sh`) must match the build. This has not been run on Setonix: try one `snakemake flags/render_full_box_0100.done` first and read `logs/render_*.err`.
- The workflow logic (which snapshots are rendered and when pruning waits for them) has been checked with `snakemake -n` and with a stand-in `sbatch`, not with real jobs.

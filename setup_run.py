#!/usr/bin/env python3
"""Set up a Hi-SURFS-type run on scratch from one YAML file.

    python3 setup_run.py my_run.yaml            # builds <scratch_dir>/<name>/ with every script and config
    python3 setup_run.py my_run.yaml --dry-run  # lists what it would write and changes nothing
    python3 setup_run.py my_run.yaml --force    # also overwrite files that already exist and differ

Site-specific settings (Slurm account, partition, scratch directory, node layout, executable paths, modules, archive remote) belong in
site.yaml, which is not committed (see site.example.yaml); the run YAML holds only the run itself.

The YAML holds the run parameters (box size, resolution, cosmology, snapshot cadence, resources) and the
paths to the executables and to scratch; see example_run.yaml. Everything else is derived: the softening, the
gravity mesh, the scale factors, the output list, the HBT-HERONS snapshot range, the Snakemake settings and
the tree-code parameters, so that they cannot disagree with one another.

The files are made from the templates in templates/ by replacing @NAME@ placeholders. Nothing is submitted.
Existing files that differ are left alone (with a warning) unless --force is given, so that re-running this
cannot change the configuration of a simulation that is already under way.

Needs Python 3 and PyYAML only (the same environment that runs Snakemake).
"""
import argparse
import math
import os
import re
import shutil
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "swift"))
from make_output_list import make_output_list, make_output_list_log_a, write_stride_list          # noqa: E402  (same function the standalone script uses)

RHO_CRIT = 2.775366e11          # critical density in Msun/h per (Mpc/h)^3
UNSET = "UNSET_{}"              # what an executable that was not given is replaced by

# Steps that load modules; each needs a `modules:` entry in the site file (or the run YAML).
MODULE_STEPS = ("swift", "hbt", "cosmokit", "monofonic", "trees", "imbas")


# ---- reading and checking the configuration ---------------------------------------------------------------

def deep_merge(base, over):
    """`over` laid on top of `base`, key by key through nested dictionaries (a value in `over` wins)."""
    out = dict(base)
    for k, v in over.items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def find_site_file(given):
    """The site file. `given` (--site, else $HISURFS_SITE) may be a file, a directory holding site.yaml, or a name, which
    means ~/.config/hisurfs/<name>/site.yaml. With neither: ./site.yaml next to this script, then ~/.config/hisurfs/site.yaml."""
    given = given or os.environ.get("HISURFS_SITE")
    if given:
        p = Path(given).expanduser()
        for c in (p, p / "site.yaml", Path.home() / ".config" / "hisurfs" / given / "site.yaml"):
            if c.is_file():
                return c
        sys.exit(f"error: no site file found for '{given}' (tried it as a file, as a directory with site.yaml, "
                 f"and as ~/.config/hisurfs/{given}/site.yaml)")
    for c in (REPO / "site.yaml", Path.home() / ".config" / "hisurfs" / "site.yaml"):
        if c.is_file():
            return c
    return None


def need(d, *keys):
    """d[k1][k2]... or a readable error naming the missing key."""
    cur, path = d, []
    for k in keys:
        path.append(k)
        if not isinstance(cur, dict) or k not in cur or cur[k] is None:
            sys.exit(f"error: the config needs '{'.'.join(path)}'")
        cur = cur[k]
    return cur


def get(d, *keys, default=None):
    cur = d
    for k in keys:
        if not isinstance(cur, dict) or cur.get(k) is None:
            return default
        cur = cur[k]
    return cur


def hours(walltime):
    """Slurm wall time (H:MM:SS or D-H:MM:SS) in hours."""
    days, _, rest = walltime.partition("-") if "-" in walltime else ("0", "", walltime)
    parts = [float(x) for x in rest.split(":")]
    while len(parts) < 3:
        parts.insert(0, 0.0)
    return float(days) * 24 + parts[0] + parts[1] / 60 + parts[2] / 3600


def g(x, digits=7):
    return f"{x:.{digits}g}"


def build_values(cfg, scratch_override=None):
    """All placeholder values, derived from the config."""
    name = need(cfg, "run", "name")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", str(name)):
        sys.exit("error: run.name may only contain letters, digits, '_', '.' and '-'")
    scratch = Path(os.path.expandvars(os.path.expanduser(scratch_override or need(cfg, "run", "scratch_dir"))))
    run_dir = scratch / name

    box = float(need(cfg, "simulation", "box_size"))
    n = int(need(cfg, "simulation", "n_particles"))
    h = float(need(cfg, "simulation", "cosmology", "h"))
    om = float(need(cfg, "simulation", "cosmology", "omega_m"))
    ob = float(need(cfg, "simulation", "cosmology", "omega_b"))
    sigma8 = float(need(cfg, "simulation", "cosmology", "sigma_8"))
    ns = float(need(cfg, "simulation", "cosmology", "n_s"))
    ol = 1.0 - om                                         # flat
    if not 0 < ob < om < 1:
        sys.exit("error: need 0 < omega_b < omega_m < 1")

    z_start = float(get(cfg, "simulation", "z_start", default=99.0))
    z_end = float(get(cfg, "simulation", "z_end", default=4.0))
    z_first = float(get(cfg, "snapshots", "z_first", default=30.0))
    spacing_mode = str(get(cfg, "snapshots", "spacing", default="time"))
    if not z_start > z_first > z_end >= 0:
        sys.exit("error: need z_start > snapshots.z_first > z_end >= 0")
    if spacing_mode == "time":
        segments = [(float(z), float(dt)) for z, dt in
                    get(cfg, "snapshots", "segments", default=[[6, 10], [z_end, 15]])]
        if abs(segments[-1][0] - z_end) > 1e-9:
            sys.exit(f"error: the last snapshots.segments entry must end at z_end={z_end:g}, not {segments[-1][0]:g}")
        z_list = make_output_list(h, om, z_first, segments)
    elif spacing_mode == "log_a":
        z_list = make_output_list_log_a(z_first, z_end, int(need(cfg, "snapshots", "n_intervals")))
    else:
        sys.exit("error: snapshots.spacing must be 'time' or 'log_a'")
    n_out = len(z_list)

    frac = float(get(cfg, "simulation", "softening_fraction", default=0.04))
    mesh_factor = int(get(cfg, "simulation", "mesh_factor", default=2))
    spacing = box / n / h                                  # Mpc
    soft = spacing * frac                                  # comoving, Mpc
    m_part = om * RHO_CRIT * box ** 3 / n ** 3

    # How a node is used by the MPI + OpenMP steps (HBT-HERONS, cosmokit, monofonIC; SWIFT unless resources.swift says
    # otherwise): ranks per node (usually one per socket) and OpenMP threads per rank. These depend on the machine.
    node_ranks = int(need(cfg, "node", "ranks_per_node"))
    node_threads = int(need(cfg, "node", "threads_per_rank"))

    res = lambda step, key, default=None: get(cfg, "resources", step, key, default=default)
    swift_time = res("swift", "time", "24:00:00")
    nmesh_pk = int(res("cosmokit", "nmesh", n))
    exe = lambda key: os.path.expandvars(os.path.expanduser(str(get(cfg, "executables", key)))) \
        if get(cfg, "executables", key) else UNSET.format(key)
    mods = lambda key: get(cfg, "modules", key, default="UNSET_modules_" + key)
    boolean = lambda v: "true" if v else "false"

    # Rendering. With no render.views given, one view of the whole box (SWIFT's box is in Mpc, not Mpc/h), a slab
    # `depth` thick along the line of sight, centred on the box.
    box_mpc = box / h
    views = get(cfg, "render", "views") or {
        "full_box": {"xc": g(box_mpc / 2), "yc": g(box_mpc / 2), "zc": g(box_mpc / 2), "lbox": g(box_mpc),
                     "depth": g(min(box_mpc, 10.0)), "image_size": "2048,2048", "layer_ngb": 64}}
    def yaml_value(x):
        """Numbers bare, anything else (such as the pair "2048,2048") quoted."""
        try:
            float(x)
            return str(x)
        except ValueError:
            return '"' + str(x) + '"'
    views_yaml = "  views:\n" + "".join(
        f"    {name}: {{" + ", ".join(f"{k}: {yaml_value(x)}" for k, x in opts.items()) + "}\n"
        for name, opts in views.items())
    render_mode = str(get(cfg, "render", "mode", default="inrun"))
    if render_mode not in ("inrun", "post"):
        sys.exit("error: render.mode must be 'inrun' or 'post'")

    hbt_mode = str(get(cfg, "workflow", "hbt_mode", default="inrun"))
    if hbt_mode not in ("inrun", "post"):
        sys.exit("error: workflow.hbt_mode must be 'inrun' or 'post'")

    vals = {
        "RUN_NAME": name, "RUN_DIR": str(run_dir),
        "ACCOUNT": need(cfg, "run", "account"), "PARTITION": need(cfg, "run", "partition"),
        # simulation
        "BOX_SIZE": g(box), "N_PART": str(n), "M_PART": g(m_part, 3),
        "H": g(h), "H0": g(100 * h), "OMEGA_M": g(om), "OMEGA_B": g(ob), "OMEGA_CDM": g(om - ob),
        "OMEGA_L": g(ol), "SIGMA_8": g(sigma8), "N_S": g(ns), "SEED": str(int(get(cfg, "simulation", "seed", default=12345))),
        "Z_START": g(z_start), "Z_END": g(z_end), "Z_FIRST": g(z_first),
        "A_BEGIN": g(1 / (1 + z_start)), "A_END": g(1 / (1 + z_end)),
        "SOFT_FRACTION": g(frac), "SOFT_MPC": g(soft), "SPACING_MPC": g(spacing, 5),
        "MESH_FACTOR": str(mesh_factor), "MESH_SIDE": str(n * mesh_factor),
        "MIN_GROUP_SIZE": str(int(get(cfg, "simulation", "fof_min_group_size", default=20))),
        "ZERO_RADIATION": "true" if get(cfg, "simulation", "zero_radiation", default=True) else "false",
        "USEMETIS": "1" if get(cfg, "simulation", "use_metis", default=True) else "0",
        "MAX_TOP_LEVEL_CELLS": str(int(get(cfg, "simulation", "max_top_level_cells", default=32))),
        # snapshots
        "N_OUTPUTS": str(n_out), "MAX_INDEX": str(n_out - 1), "MAX_INDEX4": f"{n_out - 1:04d}",
        "KEEP_EVERY": str(int(get(cfg, "snapshots", "keep_every", default=10))),
        "HBT_MODE": hbt_mode,
        "CHUNK_SIZE": str(int(get(cfg, "snapshots", "chunk_size", default=5))),
        # SWIFT
        "SWIFT_NODES": str(int(need(cfg, "resources", "swift", "nodes"))),
        "SWIFT_RANKS_PER_NODE": str(int(res("swift", "ranks_per_node", node_ranks))),
        "SWIFT_THREADS": str(int(res("swift", "threads", node_threads))),
        "SWIFT_TIME": swift_time,
        "MAX_RUN_HOURS": g(max(hours(swift_time) - 1.0, 0.5)),
        "RESTART_DELTA_HOURS": g(float(get(cfg, "simulation", "restart_delta_hours", default=6.0))),
        "SWIFT_EXEC": exe("swift"),
        "MODULES_SWIFT": mods("swift"),
        "PARMETIS_LIB": exe("parmetis_lib"), "METIS_LIB": exe("metis_lib"),
        # HBT-HERONS, workflow
        "HBT_EXEC": exe("hbt"), "MODULES_HBT": mods("hbt"),
        "HBT_NODES": str(int(res("hbt", "nodes", 1))), "HBT_TIME": res("hbt", "time", "01:00:00"),
        "SPECTRA_ENABLED": "true" if get(cfg, "spectra", "enabled", default=True) else "false",
        "SPECTRA_EVERY": str(int(get(cfg, "spectra", "every", default=1))),
        "MAX_PARALLEL_JOBS": str(int(get(cfg, "workflow", "max_parallel_jobs", default=2))),
        "PRUNE_DRY_RUN": boolean(get(cfg, "workflow", "prune_dry_run", default=True)),
        "PYTHON_ENV": exe("python_env"),
        "ARCHIVE_ENABLED": boolean(get(cfg, "archive", "enabled", default=False)),
        "ARCHIVE_REMOTE": get(cfg, "archive", "remote",
                              default=(get(cfg, "archive", "remote_base").rstrip("/") + "/" + name
                                       if get(cfg, "archive", "remote_base") else "TODO:bucket/" + name)),
        "ARCHIVE_EXECUTE": boolean(get(cfg, "archive", "execute", default=False)),
        "NODE_RANKS": str(node_ranks), "NODE_THREADS": str(node_threads),
        # rendering (imbas_renderer, layers mode)
        "RENDER_ENABLED": boolean(get(cfg, "render", "enabled", default=False)),
        "RENDER_MODE": render_mode,
        "RENDER_EVERY": str(int(get(cfg, "render", "every", default=1))),
        "RENDER_TIME": res("render", "time", "00:30:00"),
        "RENDER_CPUS": str(int(res("render", "cpus", 32))), "RENDER_MEM": str(res("render", "mem", "58G")),
        "RENDER_VIEWS": views_yaml.rstrip("\n"),
        "IMBAS_EXEC": exe("imbas_render"), "MODULES_IMBAS": mods("imbas"),
        # trees
        "BUILD_TREES_EXEC": exe("build_trees"), "MODULES_TREES": mods("trees"),
        "NTREEFILE": str(int(get(cfg, "workflow", "ntreefile", default=64))),
        "TREES_NODES": str(int(res("trees", "nodes", 1))),
        "TREES_RANKS_PER_NODE": str(int(res("trees", "ranks_per_node", 8))),
        "TREES_TIME": res("trees", "time", "04:00:00"),
        "NPROC_IO": str(min(int(res("trees", "nodes", 1)) * int(res("trees", "ranks_per_node", 8)), 128)),
        # cosmokit
        "COSMOKIT_EXEC": exe("cosmokit"), "MODULES_COSMOKIT": mods("cosmokit"),
        "PK_NMESH": str(nmesh_pk), "PK_NODES": str(int(res("cosmokit", "nodes", 1 if nmesh_pk <= 1024 else 8))),
        "PK_TIME": res("cosmokit", "time", "02:00:00"),
        # monofonIC
        "MONOFONIC_EXEC": exe("monofonic"), "MODULES_MONOFONIC": mods("monofonic"),
        "IC_NODES": str(int(need(cfg, "resources", "ics", "nodes"))),
        "IC_TIME": res("ics", "time", "04:00:00"), "IC_THREADS": str(int(res("ics", "threads", node_threads))),
    }
    return vals, z_list, run_dir


# ---- writing files -----------------------------------------------------------------------------------------

PLACEHOLDER = re.compile(r"@([A-Z][A-Z0-9_]*)@")


def render(template, values):
    text = (REPO / "templates" / template).read_text()
    missing = sorted(set(PLACEHOLDER.findall(text)) - set(values))
    if missing:
        sys.exit(f"error: template {template} has placeholders with no value: {', '.join(missing)}")
    return PLACEHOLDER.sub(lambda m: values[m.group(1)], text)


class Writer:
    def __init__(self, dry, force):
        self.dry, self.force, self.skipped = dry, force, []

    def write(self, path, text, executable=False):
        path = Path(path)
        if path.exists() and path.read_text() == text:
            print(f"  same      {path}")
            return
        if path.exists() and not self.force:
            print(f"  EXISTS    {path} (differs; left alone, use --force to overwrite)")
            self.skipped.append(path)
            return
        print(f"  {'would write' if self.dry else 'write'}  {path}")
        if not self.dry:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
            if executable:
                path.chmod(0o755)

    def copy(self, src, dst):
        self.write(dst, Path(src).read_text())

    def mkdir(self, path):
        if not self.dry:
            Path(path).mkdir(parents=True, exist_ok=True)


def steps_text(v, run_dir):
    r = run_dir
    if v["HBT_MODE"] == "inrun":
        hbt_step = ("HBT-HERONS and pruning, started while SWIFT runs. Check `workflow/config.yaml`; with `prune_dry_run: true` nothing\n"
                    "   is deleted. When the dry run lists only what you expect to lose, remove `workflow/flags/prune_*.done`, set it to\n"
                    "   false and start the driver again.")
        hbt_cmd = f"cd {r}/workflow && snakemake -n && sbatch run_snakemake.sbatch"
    else:
        hbt_step = ("Spectra (and renders) while SWIFT runs, with `hbt_mode: post` in `workflow/config.yaml`; nothing is pruned.\n"
                    "   HBT-HERONS is run afterwards, once SWIFT has finished, as the target `hbt_all` (chunks in order).")
        hbt_cmd = (f"cd {r}/workflow && snakemake -n && sbatch run_snakemake.sbatch     # while SWIFT runs: spectra, renders\n"
                   f"       cd {r}/workflow && snakemake -n hbt_all                          # after SWIFT: HBT-HERONS")
    return f"""# {v['RUN_NAME']}: steps

Made by `setup_run.py` from `RUN_CONFIG.yaml`. {v['N_PART']}^3 particles in {v['BOX_SIZE']} Mpc/h,
z = {v['Z_START']} to {v['Z_END']}, {v['N_OUTPUTS']} outputs (indices 0 to {v['MAX_INDEX']}).
Anything marked UNSET_ below is an executable that was not in the config; set it, or edit the script.

1. Initial conditions (monofonIC). Check `ICs/monofonIC.conf`, then

       cd {r}/ICs && sbatch submit_monofonIC.sbatch

   The file `ICs/{v['RUN_NAME']}_swift.hdf5` is what SWIFT reads.

2. SWIFT, with inline FoF. Resubmit with a dependency if it outlasts the wall time; it restarts by itself.

       cd {r} && sbatch submit_swift.sbatch
       sbatch --dependency=afterany:<jobid> submit_swift.sbatch

3. {hbt_step}

       {hbt_cmd}

4. Merger trees (the build_trees command line is still a TODO in the script).

       cd {r} && sbatch submit_trees.sbatch

5. Projected images (imbas_renderer, layers mode). Set `render.enabled: true` in `workflow/config.yaml`. With
   `mode: inrun` the driver in step 3 renders each snapshot before it can be pruned. With `mode: post` run, after the
   run, `cd {r}/workflow && snakemake render_all` (add `-n` first). The grids are in `{r}/render/<view>/`; copy them to
   your laptop and colour them with `analysis/render_frames.ipynb`.

6. Power spectra of a snapshot.

       cd {r}/spectra && sbatch --export=ALL,INPUT={r}/snapshots/snap_NNNN/snap_NNNN.hdf5 submit_cosmokit_pk.sbatch

7. Archive to the remote (also done by the workflow when `archive.enabled` is true in `workflow/config.yaml`).

       python3 {r}/workflow/tools/archive_and_clean.py --run-dir {r} --remote {v['ARCHIVE_REMOTE']} --max-index {v['MAX_INDEX']}
"""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("config", type=Path, help="run YAML (see example_run.yaml)")
    ap.add_argument("--site", help="site settings (account, scratch, node layout, executables, modules): a file, a directory, or a name for "
                    "~/.config/hisurfs/<name>/site.yaml. Default: $HISURFS_SITE, ./site.yaml, ~/.config/hisurfs/site.yaml. See site.example.yaml")
    ap.add_argument("--scratch-dir", help="override run.scratch_dir (for testing)")
    ap.add_argument("--dry-run", action="store_true", help="list what would be written; write nothing")
    ap.add_argument("--force", action="store_true", help="overwrite existing files that differ")
    a = ap.parse_args()

    cfg = yaml.safe_load(a.config.read_text())
    site_file = find_site_file(a.site)
    if site_file:
        cfg = deep_merge(yaml.safe_load(site_file.read_text()) or {}, cfg)     # the run YAML wins over the site file
        print(f"site settings from {site_file}")
    else:
        print("no site file found (see site.example.yaml): account, partition, scratch_dir, node, modules and executables must then be in the run YAML")
    v, z_list, run_dir = build_values(cfg, a.scratch_dir)
    w = Writer(a.dry_run, a.force)

    print(f"{'DRY RUN: ' if a.dry_run else ''}{v['RUN_NAME']} -> {run_dir}")
    print(f"  {v['N_PART']}^3 in {v['BOX_SIZE']} Mpc/h, m_p = {v['M_PART']} Msun/h, softening {v['SOFT_MPC']} Mpc comoving, "
          f"mesh {v['MESH_SIDE']}, {v['N_OUTPUTS']} outputs (z = {z_list[0]:.2f} -> {z_list[-1]:.2f})")

    for d in ("", "logs", "ICs/logs", "workflow/logs", "spectra/logs"):
        w.mkdir(run_dir / d)

    name = v["RUN_NAME"]
    # the run YAML as given, and the site file it was combined with, so that the run records what it was made from
    # (both stay on scratch)
    w.write(run_dir / "RUN_CONFIG.yaml", a.config.read_text())
    if site_file:
        w.write(run_dir / "SITE_CONFIG.yaml", site_file.read_text())
    w.write(run_dir / "output_list.txt", "# Redshift\n" + "".join(f"{z:.6f}\n" for z in z_list))
    w.write(run_dir / "redshift_list.txt", "".join(f"{i} {z:.6f}\n" for i, z in enumerate(z_list)))
    strides = [int(x) for x in get(cfg, "snapshots", "strides", default=[])]
    for st in strides:       # outputs kept when the dense list is subsampled (for HBT convergence tests)
        if not a.dry_run:
            write_stride_list(z_list, st, str(run_dir / f"redshift_list_stride_{st}.txt"))
        print(f"  stride {st}: {len(range(0, len(z_list), st))} outputs (redshift_list_stride_{st}.txt)")
    w.write(run_dir / f"{name}.yml", render("swift.yml", v))
    w.write(run_dir / "submit_swift.sbatch", render("submit_swift.sbatch", v), True)
    w.write(run_dir / f"hbt_{name}.conf", render("hbt.conf", v))
    w.write(run_dir / "params_trees.txt", render("params_trees.txt", v))
    w.write(run_dir / "submit_trees.sbatch", render("submit_trees.sbatch", v), True)
    w.write(run_dir / "ICs" / "monofonIC.conf", render("monofonIC.conf", v))
    w.write(run_dir / "ICs" / "submit_monofonIC.sbatch", render("submit_monofonIC.sbatch", v), True)
    w.write(run_dir / "spectra" / "submit_cosmokit_pk.sbatch", render("submit_cosmokit_pk.sbatch", v), True)

    wf = run_dir / "workflow"
    w.write(wf / "config.yaml", render("workflow_config.yaml", v))
    w.write(wf / "run_snakemake.sbatch", render("run_snakemake.sbatch", v), True)
    w.write(wf / "submit_hbt_chunk.sbatch", render("submit_hbt_chunk.sbatch", v), True)
    w.write(wf / "submit_imbas_render.sbatch", render("submit_imbas_render.sbatch", v), True)
    w.copy(REPO / "workflow" / "Snakefile", wf / "Snakefile")
    for tool in sorted((REPO / "workflow" / "tools").glob("*.py")):
        w.copy(tool, wf / "tools" / tool.name)
    w.write(run_dir / "STEPS.md", steps_text(v, run_dir))

    unset = sorted({k for k in re.findall(r"UNSET_\w+", " ".join(v.values()))})
    if unset:
        print("\nnot set in the config or the site file (the scripts will stop with a clear message until they are):")
        for u in unset:
            name = u[len("UNSET_"):]
            print(f"  modules.{name[len('modules_'):]}" if name.startswith("modules_") else f"  executables.{name}")
    if w.skipped:
        print(f"\n{len(w.skipped)} existing file(s) differ from what this config gives and were left alone.")
    print("\nNext: read STEPS.md in the run directory." if not a.dry_run else "\nDry run only: nothing was written.")


if __name__ == "__main__":
    main()

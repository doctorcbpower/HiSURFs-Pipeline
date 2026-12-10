#!/usr/bin/env python3
"""
Verify, archive and (optionally) prune the products of one SWIFT + HBT-HERONS run.

Layout assumed (the one written by setup_run.py; see workflow/config.yaml):
  <run>/snapshots/snap_NNNN/snap_NNNN.hdf5   virtual file, plus snap_NNNN.R.hdf5 per rank
  <run>/fof_output_NNNN.hdf5                 FoF catalogue
  <run>/hbt/NNN/SubSnap_NNN.*.hdf5           HBT-HERONS catalogues (and other files under hbt/)

Keep policy (the same as workflow/config.yaml): every FoF catalogue, every HBT
file, one full snapshot in every KEEP_EVERY (default 10) and the last one, plus the
parameter files, timesteps and logs. The Snakemake workflow already deletes the other
snapshots chunk by chunk, so this script is mainly for copying the keep-list to the archive remote
and for finding (and with --prune removing) anything the workflow left behind.

Steps, each stopping the script if it fails:
  1. verify   every FoF catalogue, every HBT catalogue and every kept snapshot exists
  2. archive  rclone copy of the keep-list to the archive destination
  3. check    rclone check, one-way, on the same list
  4. prune    only with --prune: remove leftover snapshots not on the keep-list,
              and only where that snapshot's HBT and FoF files exist

It is a DRY RUN unless --execute is given: it prints the plan and the leftover
snapshots and changes nothing.

Example:
  archive_and_clean.py --run-dir <run_dir> \
      --remote <rclone remote>:<bucket>/L50_N512 --max-index 125
  archive_and_clean.py ... --execute --prune
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def snap_dir(run, i):
    return run / "snapshots" / f"snap_{i:04d}"


def fof_file(run, i):
    return run / f"fof_output_{i:04d}.hdf5"


def hbt_files(run, i):
    return sorted((run / "hbt" / f"{i:03d}").glob(f"SubSnap_{i:03d}.*.hdf5"))


def is_kept(i, max_index, keep_every):
    return i % keep_every == 0 or i == max_index


def verify(run, max_index, keep_every):
    """Return (problems, leftovers). Leftovers are non-kept snapshots still on disk."""
    problems, leftovers = [], []
    for i in range(max_index + 1):
        if not fof_file(run, i).exists():
            problems.append(f"output {i:04d}: no FoF catalogue")
        if not hbt_files(run, i):
            problems.append(f"output {i:04d}: no HBT catalogue")
        present = snap_dir(run, i).is_dir()
        if is_kept(i, max_index, keep_every) and not present:
            problems.append(f"output {i:04d}: snapshot should be kept but is missing")
        if present and not is_kept(i, max_index, keep_every):
            leftovers.append(i)
    return problems, leftovers


def keep_list(run, max_index, keep_every):
    """Paths relative to the run directory."""
    keep = []
    for i in range(max_index + 1):
        keep.append(fof_file(run, i))
        if is_kept(i, max_index, keep_every):
            keep.extend(p for p in snap_dir(run, i).rglob("*") if p.is_file())
    for d in ("hbt", "logs", "workflow", "spectra"):
        if (run / d).is_dir():
            keep.extend(p for p in (run / d).rglob("*") if p.is_file())
    for pattern in ("*.yml", "*.conf", "output_list.txt", "timesteps.txt",
                    "statistics.txt", "swift_done", "*parameters*"):
        keep.extend(p for p in run.glob(pattern) if p.is_file())
    return sorted({str(p.relative_to(run)) for p in keep})


def sh(cmd, dry):
    print("  $", " ".join(cmd))
    if not dry:
        subprocess.run(cmd, check=True)


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--run-dir", required=True, type=Path)
    p.add_argument("--remote", required=True, help="rclone destination, e.g. <rclone remote>:<bucket>/L50_N512")
    p.add_argument("--max-index", type=int, default=125, help="last output index (config.yaml max_index)")
    p.add_argument("--keep-every", type=int, default=10)
    p.add_argument("--prune", action="store_true", help="also remove leftover snapshots")
    p.add_argument("--rclone", default="rclone")
    p.add_argument("--execute", action="store_true", help="really copy (and delete with --prune)")
    a = p.parse_args()
    run, dry = a.run_dir.resolve(), not a.execute
    print(f"{'DRY RUN' if dry else 'EXECUTING'}: {run} -> {a.remote}")

    print("1. verify")
    problems, leftovers = verify(run, a.max_index, a.keep_every)
    if problems:
        print("  stopping, products are missing:")
        for line in problems[:40]:
            print("   -", line)
        if len(problems) > 40:
            print(f"   ... and {len(problems) - 40} more")
        sys.exit(1)
    print("  all FoF and HBT catalogues and all kept snapshots are present")
    print(f"  leftover snapshots not on the keep-list: {leftovers if leftovers else 'none'}")

    files = keep_list(run, a.max_index, a.keep_every)
    print(f"  keep-list: {len(files)} files")
    with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False) as f:
        f.write("\n".join(files) + "\n")
        listfile = f.name

    print("2. archive")
    sh([a.rclone, "copy", str(run), a.remote, "--files-from", listfile,
        "--checksum", "--transfers", "8"], dry)
    print("3. check")
    sh([a.rclone, "check", str(run), a.remote, "--files-from", listfile, "--one-way"], dry)

    print("4. prune")
    if not a.prune:
        print("  skipped (give --prune to remove the leftover snapshots)")
    for i in leftovers if a.prune else []:
        print(f"  remove {snap_dir(run, i)}")
        if not dry:
            shutil.rmtree(snap_dir(run, i))
    print("dry run complete; re-run with --execute to apply" if dry else "done")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""
Performance reports for a SWIFT + HBT + tree-building run.

Two subcommands, each writes a PNG (plots, not tables) and prints a short summary.

  timesteps   SWIFT's timesteps.txt: wall-clock per step, cumulative cost against
              redshift, and the number of steps per snapshot interval.
  sacct       Slurm accounting: peak memory (MaxRSS) per rank and elapsed time for
              each job step. This is the reliable memory measure for MPI jobs.

Examples:
  perf_report.py timesteps timesteps.txt --output perf_timesteps.png
  perf_report.py sacct 1234567 1234890 --output perf_memory.png

The HBT chunk jobs are already recorded by the Snakefile in logs/hbt_K.log (a sacct
record each); for those, MaxRSS is the per-rank peak memory.
"""
import argparse
import re
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")                      # no display on the cluster
import matplotlib.pyplot as plt
import numpy as np


# ---------------------------------------------------------------- timesteps ---

def read_timesteps(path, wall_col=None):
    """
    Read SWIFT's timesteps.txt. Column names come from the last '#' line that
    mentions the wall-clock time; they are picked out with a regex because the
    spacing differs between SWIFT versions. If the number of names does not match
    the number of data columns, give --wall-col (and --a-col) explicitly.
    """
    header, rows = None, []
    for line in Path(path).read_text().splitlines():
        if line.startswith("#"):
            if "Wall-clock" in line:
                header = line
        elif line.strip():
            rows.append([float(x) for x in line.split()])
    data = np.array(rows)
    if header is None and wall_col is None:
        raise SystemExit("no header with 'Wall-clock' found; pass --wall-col and --a-col")
    names = re.findall(r"Wall-clock time \[ms\]|Dead time \[ms\]|[A-Za-z][A-Za-z\-]*", header or "")
    if len(names) != data.shape[1] and wall_col is None:
        raise SystemExit(f"header has {len(names)} names {names} but data has "
                         f"{data.shape[1]} columns; pass --wall-col and --a-col")
    col = {n: i for i, n in enumerate(names)} if len(names) == data.shape[1] else {}
    return data, col


def cmd_timesteps(args):
    data, col = read_timesteps(args.file, args.wall_col)
    wall = data[:, args.wall_col if args.wall_col is not None else col["Wall-clock time [ms]"]] / 1000.0  # s
    a = data[:, args.a_col if args.a_col is not None else col["Scale-factor"]]
    z = 1.0 / a - 1.0
    step_dt = data[:, col["Time-step"]] if "Time-step" in col else None
    cum_h = np.cumsum(wall) / 3600.0

    # Snapshot intervals: bin steps by the output list, if given, else by 100 equal bins in log a.
    if args.output_list:
        zs = np.loadtxt(args.output_list, comments="#")
        edges = np.sort(1.0 / (1.0 + zs))
    else:
        edges = np.exp(np.linspace(np.log(a.min()), np.log(a.max()), 101))
    nsteps, _ = np.histogram(a, bins=edges)
    centres = np.sqrt(edges[1:] * edges[:-1])

    fig, ax = plt.subplots(1, 3, figsize=(15, 4), constrained_layout=True)
    ax[0].semilogy(a, wall, ".", ms=2)
    ax[0].set(xlabel="scale factor", ylabel="wall-clock per step [s]", title="Cost of each step")
    ax[1].plot(z, cum_h)
    ax[1].set(xlabel="redshift", ylabel="cumulative wall-clock [h]", title="Cumulative cost")
    ax[1].invert_xaxis()
    ax[2].plot(1.0 / centres - 1.0, nsteps, "o-", ms=3)
    ax[2].set(xlabel="redshift", ylabel="steps per interval", title="Steps per snapshot interval")
    ax[2].invert_xaxis()
    fig.savefig(args.output, dpi=150)

    print(f"steps: {len(wall)}   total wall-clock: {wall.sum()/3600:.2f} h")
    print(f"per step: median {np.median(wall):.2f} s, mean {wall.mean():.2f} s, max {wall.max():.1f} s")
    worst = np.sort(wall)[::-1][: max(1, len(wall) // 100)]
    print(f"slowest 1% of steps take {100*worst.sum()/wall.sum():.1f}% of the time")
    if "Dead time [ms]" in col:
        print(f"dead time: {100*data[:, col['Dead time [ms]']].sum()/1000/wall.sum():.1f}% of wall-clock")
    print(f"wrote {args.output}")


# -------------------------------------------------------------------- sacct ---

def to_gb(text):
    """Convert sacct memory strings such as '123456K' or '12G' to GB."""
    if not text:
        return np.nan
    scale = {"K": 1 / 1024**2, "M": 1 / 1024, "G": 1.0, "T": 1024.0}
    return float(text[:-1]) * scale[text[-1]] if text[-1] in scale else float(text) / 1024**3


def to_hours(text):
    """Convert sacct elapsed strings (D-HH:MM:SS or HH:MM:SS) to hours."""
    days, _, rest = text.rpartition("-")
    h, m, s = (float(x) for x in rest.split(":"))
    return (float(days) * 24 if days else 0) + h + m / 60 + s / 3600


def cmd_sacct(args):
    fmt = "JobID,JobName,State,Elapsed,NNodes,NTasks,MaxRSS,ReqMem"
    if args.from_file:                                   # for testing without Slurm
        text = Path(args.from_file).read_text()
    else:
        text = subprocess.run(["sacct", "-j", ",".join(args.jobs), "-P", "-n",
                               f"--format={fmt}"], capture_output=True, text=True, check=True).stdout
    labels, peak, hours = [], [], []
    for line in text.splitlines():
        jobid, name, state, elapsed, nnodes, ntasks, maxrss, _ = line.split("|")
        # MaxRSS is only filled for job steps (.0, .batch), not the parent job line.
        if maxrss and not jobid.endswith(".batch"):
            labels.append(f"{jobid}\n{name}")
            peak.append(to_gb(maxrss))
            hours.append(to_hours(elapsed))
            print(f"{jobid:>16} {name:<22} {state:<10} {elapsed:>12}  "
                  f"MaxRSS/rank {to_gb(maxrss):7.2f} GB  tasks {ntasks}")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4), constrained_layout=True)
    x = np.arange(len(labels))
    ax[0].bar(x, peak); ax[0].set(ylabel="peak memory per rank [GB]", title="Peak memory (MaxRSS)")
    ax[1].bar(x, hours); ax[1].set(ylabel="elapsed [h]", title="Elapsed time")
    for a in ax:
        a.set_xticks(x); a.set_xticklabels(labels, fontsize=7)
    fig.savefig(args.output, dpi=150)
    print(f"wrote {args.output}")


# --------------------------------------------------------------------- main ---

def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("timesteps"); t.set_defaults(fn=cmd_timesteps)
    t.add_argument("file"); t.add_argument("--output", default="perf_timesteps.png")
    t.add_argument("--output-list", help="output_list.txt, to count steps per snapshot interval")
    t.add_argument("--wall-col", type=int, help="column index of wall-clock [ms] if the header cannot be parsed")
    t.add_argument("--a-col", type=int, help="column index of the scale factor")

    s = sub.add_parser("sacct"); s.set_defaults(fn=cmd_sacct)
    s.add_argument("jobs", nargs="*", help="Slurm job IDs (all restarts of the run)")
    s.add_argument("--output", default="perf_memory.png")
    s.add_argument("--from-file", help="read saved 'sacct -P' output instead of calling sacct")

    args = p.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()

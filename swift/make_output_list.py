#!/usr/bin/env python3
"""Generate a SWIFT output_list file with snapshots spaced uniformly in cosmic time.

The spacing is set by a list of segments, each "until redshift z, every dt Myr". The last interval of each
segment is shortened so that the segment boundary is hit exactly. The default reproduces the Hi-SURFS list:
10 Myr from z=30 to z=6, then 15 Myr from z=6 to z=4 (126 outputs).

Cosmology is flat LCDM, matter plus Lambda only. Radiation is ignored, which is fine here because the times
are only used to set the spacing. For a flat universe the cosmic time has a closed form,
    t(a) = 2 / (3 H0 sqrt(OL)) * asinh( sqrt(OL/Om) * a^1.5 ),
so this needs only the standard library (it runs on a bare Python on a login node).

Command line (writes output_list.txt, and redshift_list.txt for the tree code, in the current directory):
    python3 make_output_list.py                              # SURFS cosmology, Hi-SURFS cadence
    python3 make_output_list.py --h 0.6751 --omega-m 0.3121 --z-first 30 --segments 6:10 4:15
"""
import argparse
import math

DEFAULT_SEGMENTS = [(6.0, 10.0), (4.0, 15.0)]       # (redshift reached, cadence in Myr)

MPC_KM = 3.0857e19                                  # km per Mpc
MYR_S = 3.15576e13                                  # seconds per Myr


def make_output_list(h, omega_m, z_first, segments):
    """Return the output redshifts, from z_first down to the last segment's end.

    segments: list of (z_end, dt_myr), with z_end decreasing. Times are uniform in cosmic time.
    """
    om, ol = omega_m, 1.0 - omega_m
    h0 = h * 100.0 / MPC_KM * MYR_S                 # H0 in 1/Myr
    k = 2.0 / (3.0 * h0 * math.sqrt(ol))
    s = math.sqrt(ol / om)

    def t_of_a(a):
        return k * math.asinh(s * a ** 1.5)

    def a_of_t(t):
        return (math.sinh(t / k) / s) ** (2.0 / 3.0)

    z_edges = [z_first] + [z for z, _ in segments]
    if any(z1 >= z0 for z0, z1 in zip(z_edges[:-1], z_edges[1:])):
        raise ValueError("segment end redshifts must decrease from z_first")
    t_edges = [t_of_a(1.0 / (1.0 + z)) for z in z_edges]

    times = [t_edges[0]]
    for (t0, t1), (_, dt) in zip(zip(t_edges[:-1], t_edges[1:]), segments):
        n = int(math.ceil((t1 - t0) / dt - 1e-9))
        times += [t0 + dt * i for i in range(1, n)] + [t1]   # the last step is shortened to land on t1
    return [1.0 / a_of_t(t) - 1.0 for t in times]


def write_lists(z_list, output_list="output_list.txt", redshift_list="redshift_list.txt"):
    """output_list.txt is read by SWIFT; redshift_list.txt (index, z) is read by the tree code."""
    with open(output_list, "w") as f:
        f.write("# Redshift\n")
        f.writelines(f"{z:.6f}\n" for z in z_list)
    with open(redshift_list, "w") as f:
        f.writelines(f"{i} {z:.6f}\n" for i, z in enumerate(z_list))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--h", type=float, default=0.6751)
    p.add_argument("--omega-m", type=float, default=0.3121)
    p.add_argument("--z-first", type=float, default=30.0)
    p.add_argument("--segments", nargs="+", default=[f"{z:g}:{dt:g}" for z, dt in DEFAULT_SEGMENTS],
                   help="z_end:dt_myr pairs, e.g. 6:10 4:15")
    a = p.parse_args()
    segments = [(float(s.split(":")[0]), float(s.split(":")[1])) for s in a.segments]
    z = make_output_list(a.h, a.omega_m, a.z_first, segments)
    write_lists(z)
    print(f"{len(z)} outputs, z = {z[0]:.3f} -> {z[-1]:.3f}; wrote output_list.txt and redshift_list.txt")


if __name__ == "__main__":
    main()

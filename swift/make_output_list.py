#!/usr/bin/env python3
"""Generate a SWIFT output_list file for the L50N2048 rerun.

Snapshot spacing is uniform in cosmic time:
  10 Myr from z=30 to z=6, then 15 Myr from z=6 to z=4.
The last interval before each boundary is shortened so that z=6 and z=4
are hit exactly.

Cosmology: SURFS (Planck 2016), matter + Lambda only. Radiation is ignored,
which is fine here because the times are only used to set the spacing.
"""
import numpy as np
from scipy.integrate import quad
from scipy.optimize import brentq

h, Om, OL = 0.6751, 0.3121, 0.6879

# H0 in 1/Myr: (h*100 km/s/Mpc) -> 1/s -> 1/Myr
H0 = h * 100.0 * 1e3 / 3.0857e22 * 3.15576e13


def t_of_a(a):
    """Cosmic time (Myr) at scale factor a."""
    integrand = lambda x: 1.0 / (x * np.sqrt(Om / x**3 + OL))
    return quad(integrand, 0.0, a)[0] / H0


def a_of_t(t):
    """Invert t(a) numerically."""
    return brentq(lambda a: t_of_a(a) - t, 1e-4, 1.0)


def times(t_start, t_end, dt):
    """Times from t_start to t_end in steps of dt; always ends exactly on t_end."""
    n = int(np.ceil((t_end - t_start) / dt - 1e-9))
    ts = list(t_start + dt * np.arange(n))
    ts.append(t_end)
    return ts


z_hi, z_mid, z_lo = 30.0, 6.0, 4.0
t30, t6, t4 = (t_of_a(1.0 / (1.0 + z)) for z in (z_hi, z_mid, z_lo))

early = times(t30, t6, 10.0)          # 10 Myr cadence, z=30 -> 6
late = times(t6, t4, 15.0)[1:]        # 15 Myr cadence, z=6 -> 4 (skip duplicate z=6)
all_t = early + late

a_list = [a_of_t(t) for t in all_t]
z_list = [1.0 / a - 1.0 for a in a_list]

with open("output_list.txt", "w") as f:
    f.write("# Redshift\n")
    for z in z_list:
        f.write(f"{z:.6f}\n")

dts = np.diff(all_t)
print(f"{len(z_list)} outputs, z = {z_list[0]:.3f} -> {z_list[-1]:.3f}")
print(f"{(np.array(z_list) >= 6 - 1e-6).sum()} outputs at z >= 6")
print(f"spacing: min {dts.min():.2f} Myr, max {dts.max():.2f} Myr")

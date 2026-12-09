"""Expected value of f*a*H at the IC redshift, for comparison with the velocity spectra of the ICs.

For linear ICs the velocity divergence theta = div(v) obeys theta = -f a H delta, with v the peculiar velocity in
km/s and the gradient taken in comoving Mpc. So sqrt(P_thetatheta / P_deltadelta) should be a flat line at f a H,
in km/s/Mpc, at low k. This script computes f a H from the linear growth equation for cold dark matter plus
baryons in a flat background with matter, radiation and a cosmological constant:

    d''  +  (2 + dlnH/dlna) d'  =  1.5 * Omega_cb * a^-3 / E^2 * d          (primes are d/dlna)

started in the radiation era from the Meszaros solution, d = 1 + 1.5 a/a_eq. Massive neutrinos are not
treated (they are counted as matter in the background only), so this is good to roughly a few tenths of a per cent.
It is an independent estimate, not monofonIC's own number. Needs numpy only.
"""
import numpy as np

h = 0.6751
H0 = 100 * h
Om, Ocb, Or = 0.3121, 0.0491 + 0.261587, 7.94717e-05      # values printed in the monofonIC log
OL = 1 - Om - Or                                          # flat, as in the log (Omega_DE = 0.687821)
A_IC = 0.01                                               # a at z = 99


def E2(a, Or=Or, OL=OL):
    return Om * a**-3 + Or * a**-4 + OL


def faH(Or=Or, OL=OL, nsteps=400000):
    """Integrate the growth equation in x = ln a with fourth-order Runge-Kutta; return f, H and f*a*H at A_IC."""
    aeq = Or / Om if Or > 0 else 1e-4
    a0 = 1e-7
    s = np.array([1 + 1.5 * a0 / aeq, 1.5 * a0 / aeq]) if Or > 0 else np.array([a0, a0])   # delta, delta'
    x, dx = np.log(a0), np.log(1.0 / a0) / nsteps

    def rhs(x, s):
        a = np.exp(x)
        dlnH = 0.5 * (np.log(E2(a * 1.00001, Or, OL)) - np.log(E2(a / 1.00001, Or, OL))) / (2 * np.log(1.00001))
        return np.array([s[1], -(2 + dlnH) * s[1] + 1.5 * Ocb * a**-3 / E2(a, Or, OL) * s[0]])

    for _ in range(nsteps):
        if np.exp(x + dx) >= A_IC > np.exp(x):
            f = (s[1] / s[0])           # growth rate at (very nearly) a = A_IC
            a = np.exp(x)
        k1 = rhs(x, s); k2 = rhs(x + dx / 2, s + dx / 2 * k1)
        k3 = rhs(x + dx / 2, s + dx / 2 * k2); k4 = rhs(x + dx, s + dx * k3)
        s = s + dx / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        x += dx
    H = H0 * np.sqrt(E2(a, Or, OL))
    return f, H, f * a * H


if __name__ == "__main__":
    for label, kw in (("radiation on, flat ", dict()), ("radiation off, flat", dict(Or=0.0, OL=1 - Om))):
        f, H, v = faH(**kw)
        print(f"{label}: f = {f:.5f}, H = {H:.1f} km/s/Mpc, f*a*H = {v:.2f} km/s/Mpc")

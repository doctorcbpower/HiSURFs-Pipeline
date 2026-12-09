"""Fig. 6: power spectra of the 512^3 and 2048^3 initial conditions (z = 99).

Compares cosmokit measurements of the two IC files, both on the same 74.06 Mpc box and with the same
random-number seed, so the low-k modes should be identical. Panels:

  (a) P(k) of the two ICs (and linear theory, if a table is given with --lin).
  (b) the 2048^3 spectrum divided by the 512^3 one, and the earlier 512^3 measurement
      (made on a Mac, mesh = 512, shot noise subtracted, V/N added back) divided by the new one
      (made on Setonix, mesh = 1024). The second curve checks that the Setonix build of cosmokit
      reproduces the earlier measurement.
  (c) only with --lin: each measurement divided by linear theory.

Units: k in 1/Mpc and P in Mpc^3, as written by cosmokit (the SWIFT header box is in Mpc, not Mpc/h).
The optional linear-theory file has two columns, k [1/Mpc] and P [Mpc^3] at z = 99, for example from CAMB
as in analysis/exploratory/pk.py. (The monofonIC input_powerspec file is not used: its normalisation is
not the same as P(k), so a ratio to it is not meaningful.)

Usage:  python fig6_ic_spectra_N512_N2048.py [--n2048 FILE] [--n512 FILE] [--old512 FILE] [--lin FILE] [-o OUT.png]
"""
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

KMAX_OLD = 6.0      # Mpc^-1: upper limit for the comparison with the earlier (shot-noise-subtracted) measurement
BOX = 74.06310176     # box size in Mpc (50 Mpc/h / h); the same in all the cosmokit headers


def read_pk(path):
    """cosmokit density spectrum: columns k, P0, nmodes. Header lines start with '#'."""
    k, p, n = np.loadtxt(path, unpack=True)
    return k, p, n


def main():
    ap = argparse.ArgumentParser()
    base = "/Users/00075868/Currentwork/SWIFT"
    ap.add_argument("--n2048", default=f"{base}/N2048/L50_N2048_swift.pk")
    ap.add_argument("--n512", default=f"{base}/N2048/L50_N512_swift.pk.pk")
    ap.add_argument("--old512", default="/Users/00075868/MyCodes/HiSURFs_Pipeline/runs/comparison_N512_N2048/ic_power_spectra/L50_N512_swift.pk")
    ap.add_argument("--lin", default=None, help="optional linear theory: k [1/Mpc], P [Mpc^3] at z=99")
    ap.add_argument("-o", "--output", default="fig6_ic_spectra_N512_N2048.png")
    a = ap.parse_args()

    k2048, p2048, _ = read_pk(a.n2048)
    k512, p512, _ = read_pk(a.n512)
    kold, pold, _ = read_pk(a.old512)

    # the earlier 512^3 spectrum had shot noise subtracted; add V/N back to compare like with like
    pold = pold + BOX**3 / 512**3

    # all three measurements use the same k bins (same box), so ratios can be taken bin by bin
    n = min(len(k512), len(k2048), len(kold))
    assert np.allclose(k512[:n], k2048[:n]) and np.allclose(k512[:n], kold[:n]), "k bins differ"

    knyq = {512: np.pi * 512 / BOX, 2048: np.pi * 2048 / BOX}   # particle Nyquist wavenumbers
    c512, c2048, cold = "#1b6ca8", "#c8553d", "#6a994e"

    nrow = 3 if a.lin else 2
    fig, ax = plt.subplots(nrow, 1, figsize=(7.5, 3.4 * nrow + 1), sharex=True, constrained_layout=True,
                           gridspec_kw={"height_ratios": [2.2] + [1.3] * (nrow - 1)})

    if a.lin:
        kl, pl = np.loadtxt(a.lin, unpack=True)
        ax[0].loglog(kl, pl, "k--", lw=1, label="linear theory, z = 99")
    ax[0].loglog(k512, p512, color=c512, lw=1.6, label=r"$512^3$ ICs, mesh $1024^3$")
    ax[0].loglog(k2048, p2048, color=c2048, lw=1.6, label=r"$2048^3$ ICs, mesh $2048^3$")
    ax[0].set_ylabel(r"$P(k)\ [\mathrm{Mpc}^3]$")
    ax[0].legend(frameon=False, loc="lower left")
    ax[0].set_title("Initial-condition power spectra, same box and seed (z = 99)")

    ax[1].semilogx(k2048[:n], p2048[:n] / p512[:n], color=c2048, lw=1.4,
                   label=r"$2048^3$ / $512^3$ (both Setonix)")
    # Adding a constant V/N back is only a good approximation at low k (the subtraction in cosmokit is
    # aliasing-aware, so it removes less than V/N at high k), so this comparison is shown for k < KMAX_OLD only.
    sel = kold[:n] < KMAX_OLD
    ax[1].semilogx(kold[:n][sel], pold[:n][sel] / p512[:n][sel], color=cold, lw=1.4,
                   label=rf"earlier $512^3$ (Mac, mesh 512, $+V/N$) / $512^3$ (Setonix, mesh 1024), $k<{KMAX_OLD:g}$")
    ax[1].axhline(1, color="k", ls="--", lw=0.8)
    ax[1].set_ylabel("ratio")
    ax[1].set_ylim(0.0, 2.0)
    ax[1].legend(frameon=False, loc="upper left", fontsize=8)

    if a.lin:
        lin = lambda k: np.exp(np.interp(np.log(k), np.log(kl), np.log(pl)))
        ax[2].semilogx(k512, p512 / lin(k512), color=c512, lw=1.4)
        ax[2].semilogx(k2048, p2048 / lin(k2048), color=c2048, lw=1.4)
        ax[2].axhline(1, color="k", ls="--", lw=0.8)
        ax[2].set_ylabel(r"$P / P_{\rm lin}$")
        ax[2].set_ylim(0.0, 3.0)
    ax[-1].set_xlabel(r"$k\ [\mathrm{Mpc}^{-1}]$")

    for x in ax:
        for npart, col in ((512, c512), (2048, c2048)):
            x.axvline(knyq[npart], color=col, ls=":", lw=1)
    ax[0].annotate(r"$k_{\rm Ny}(512^3)$", (knyq[512], 1), xycoords=("data", "axes fraction"), xytext=(3, -4),
                   textcoords="offset points", color=c512, rotation=90, va="top", fontsize=8)
    ax[0].annotate(r"$k_{\rm Ny}(2048^3)$", (knyq[2048], 1), xycoords=("data", "axes fraction"), xytext=(-9, -4),
                   textcoords="offset points", color=c2048, rotation=90, va="top", ha="right", fontsize=8)
    fig.savefig(a.output, dpi=160)

    # numbers quoted in the text
    for kmax in (0.5, 2.0, 10.0):
        m = k512[:n] < kmax
        r, r2 = p2048[:n][m] / p512[:n][m], pold[:n][m] / p512[:n][m]
        print(f"k < {kmax:5.1f} /Mpc ({m.sum():3d} bins): 2048/512 mean {r.mean():.6f}, max |dev| {np.abs(r - 1).max():.2e}"
              f"  |  old/new 512 mean {r2.mean():.6f}, max |dev| {np.abs(r2 - 1).max():.2e}")


if __name__ == "__main__":
    main()

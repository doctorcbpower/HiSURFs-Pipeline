"""Fig. 7: velocity power spectra of the 512^3 and 2048^3 initial conditions (z = 99).

Reads the cosmokit density spectra (.pk) and mass-weighted velocity spectra (.pk.vel) of the two IC files.
For the velocity file the columns are k, P_vv, P_long, P_trans, P_thetatheta, P_deltatheta, nmodes, where
theta = div(v). Panels:

  (a) sqrt(P_thetatheta / P_deltadelta). For linear ICs this is f a H in km/s/Mpc and is flat at low k.
      The dashed line is an independent estimate (analysis/exploratory/faH_expected.py).
  (b) the 2048^3 / 512^3 ratio of the density spectrum and of the longitudinal velocity spectrum.
  (c) the transverse fraction P_trans / P_long, which should be close to zero for curl-free ICs.
  (d) departure of the density-velocity cross-correlation from perfect anti-correlation, 1 - |r|,
      with r = P_deltatheta / sqrt(P_deltadelta P_thetatheta).

The 512^3 spectra were measured on a 1024^3 mesh, finer than the particle lattice, whereas the 2048^3 ones
used a mesh equal to the lattice. Panels (c) and (d) at high k may therefore reflect the measurement as well as the ICs.

Usage:  python fig7_ic_velocity_spectra_N512_N2048.py [--dir DIR] [--faH VALUE] [-o OUT.png]
"""
import argparse
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BOX = 74.06310176   # Mpc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="/Users/00075868/Currentwork/SWIFT/N2048", help="folder with the cosmokit outputs")
    ap.add_argument("--faH", type=float, default=374.52, help="expected f*a*H in km/s/Mpc (analysis/exploratory/faH_expected.py)")
    ap.add_argument("-o", "--output", default="fig7_ic_velocity_spectra_N512_N2048.png")
    a = ap.parse_args()

    def load(stem):
        k, pdd, _ = np.loadtxt(f"{a.dir}/{stem}", unpack=True)
        _, pvv, plo, ptr, ptt, pdt, _ = np.loadtxt(f"{a.dir}/{stem}.vel", unpack=True)
        return dict(k=k, pdd=pdd, pvv=pvv, plo=plo, ptr=ptr, ptt=ptt, pdt=pdt)

    r512, r2048 = load("L50_N512_swift.pk.pk"), load("L50_N2048_swift.pk")
    n = len(r512["k"])
    assert np.allclose(r512["k"], r2048["k"][:n]), "k bins differ"
    c512, c2048 = "#1b6ca8", "#c8553d"
    knyq = {512: np.pi * 512 / BOX, 2048: np.pi * 2048 / BOX}

    fig, ax = plt.subplots(2, 2, figsize=(11, 8), constrained_layout=True)
    (A, B), (C, D) = ax

    for r, col, lab in ((r512, c512, r"$512^3$ ICs, mesh $1024^3$"), (r2048, c2048, r"$2048^3$ ICs, mesh $2048^3$")):
        A.semilogx(r["k"], np.sqrt(r["ptt"] / r["pdd"]), color=col, lw=1.5, label=lab)
    A.axhline(a.faH, color="k", ls="--", lw=1, label=rf"$f\,a\,H$ expected = {a.faH:.1f}")
    A.set_ylim(340, 390)
    A.set_ylabel(r"$\sqrt{P_{\theta\theta}/P_{\delta\delta}}\ [\mathrm{km\,s^{-1}\,Mpc^{-1}}]$")
    A.legend(frameon=False, fontsize=8, loc="lower left")

    B.semilogx(r2048["k"][:n], r2048["pdd"][:n] / r512["pdd"], color="0.35", lw=1.4, label=r"density $P_{\delta\delta}$")
    B.semilogx(r2048["k"][:n], r2048["plo"][:n] / r512["plo"], color=c2048, lw=1.4, label=r"velocity $P_{\rm long}$")
    B.axhline(1, color="k", ls="--", lw=0.8)
    B.set_ylim(0.8, 1.2)
    B.set_ylabel(r"$2048^3\,/\,512^3$")
    B.legend(frameon=False, fontsize=8, loc="upper right")

    for r, col in ((r512, c512), (r2048, c2048)):
        C.loglog(r["k"], r["ptr"] / r["plo"], color=col, lw=1.4)
        q = np.clip(1 - np.abs(r["pdt"] / np.sqrt(r["pdd"] * r["ptt"])), 1e-12, None)
        D.loglog(r["k"], q, color=col, lw=1.4)
    C.set_ylabel(r"$P_{\rm trans}/P_{\rm long}$")
    D.set_ylabel(r"$1-|r_{\delta\theta}|$")

    for x in (A, B, C, D):
        x.set_xlabel(r"$k\ [\mathrm{Mpc}^{-1}]$")
        for npart, col in ((512, c512), (2048, c2048)):
            x.axvline(knyq[npart], color=col, ls=":", lw=1)
    fig.suptitle("Initial-condition velocity spectra, same box and seed (z = 99)")
    fig.savefig(a.output, dpi=150)

    # numbers quoted in the text
    m = r512["k"] < 1.0
    for lab, r in (("512", r512), ("2048", r2048)):
        s = np.sqrt(r["ptt"] / r["pdd"])[: n][m] if lab == "512" else np.sqrt(r["ptt"] / r["pdd"])[:n][m]
        print(f"{lab:5s} sqrt(Ptt/Pdd) for k<1: mean {s.mean():.2f}  (range {s.min():.2f} to {s.max():.2f}),  / expected {a.faH:.2f} = {s.mean() / a.faH:.4f}")
    print(f"ratio of means 512/2048 = {np.sqrt(r512['ptt'] / r512['pdd'])[m].mean() / np.sqrt(r2048['ptt'] / r2048['pdd'])[:n][m].mean():.4f}")


if __name__ == "__main__":
    main()

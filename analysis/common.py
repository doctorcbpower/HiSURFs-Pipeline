# Constants and a thin adapter for the z=4 (output 125) N128-vs-N512 comparison figures.
# The HBT-HERONS files are read by AnalysisTools (analysistools.haloio_swifthbt); this module only
# adds the diagnostic columns the figures need and holds the run-specific constants.
import os
import numpy as np
from analysistools.haloio_swifthbt import read_swifthbt

B = os.environ.get("HISURFS_DATA", ".")
h = 0.6751; Om = 0.3121; z = 4.0; Lbox = 50.0              # box in Mpc/h
SOFT = {"N128": 0.015625*h, "N512": 0.0057861*h}           # comoving Plummer softening [Mpc/h]
MP = {"N128": 5.16e9, "N512": 8.07e7}                       # particle mass [Msun/h]
SNAP = 125


def load(run):
    """Subhalo arrays (Msun/h, comoving Mpc/h, km/s) plus per-subhalo host-total mass, for one run."""
    meta, halos, s = read_swifthbt(f"{B}/{run}/hbt/{SNAP:03d}")
    H = s["HostHaloId"]; ok = H >= 0
    # Host-total bound mass and satellite count, looked up from AnalysisTools' host table.
    idx = np.searchsorted(halos["HaloID"], np.where(ok, H, 0))
    Mhost = np.where(ok, halos["Mass"][idx], s["Mass"])
    nsat_per_host = halos["NumSubhalos"] - 1
    Nsat = np.where(ok, nsat_per_host[idx], 0)
    lu, mu = meta["LengthInMpch"], meta["MassInMsunh"]
    return dict(rank=s["Rank"], nb=s["Nbound"], Mb=s["Mass"], Mhost=Mhost, Nsat=Nsat, pos=s["Pos"],
        vmax=s["VmaxPhysical"], vpeak=s["LastMaxVmaxPhysical"], rmax=s["RmaxComoving"]*lu, rhalf=s["RHalf"],
        r200=s["BoundR200CritComoving"]*lu, m200=s["BoundM200Crit"].astype(float)*mu,
        j=np.linalg.norm(s["SpecificAngularMomentum"], axis=1),
        T_U=s["SpecificSelfKineticEnergy"]/np.abs(s["SpecificSelfPotentialEnergy"]), host=H)


def kpc_phys(x_comoving_mpch): return x_comoving_mpch*1000.0/(h*(1+z))   # comoving Mpc/h -> physical kpc

import os
# Shared loaders for the z=4 (output 125) N128-vs-N512 comparison figures.
import numpy as np
B=os.environ.get("HISURFS_DATA",".")
h=0.6751; Om=0.3121; z=4.0; Lbox=50.0                      # box in Mpc/h
SOFT={"N128":0.015625*h,"N512":0.0057861*h}                # comoving Plummer softening [Mpc/h]
MP={"N128":5.16e9,"N512":8.07e7}                            # particle mass [Msun/h]
_d=np.load(f"{B}/hbt_compare/hbt125.npz")
def load(run):
    """Return dict of subhalo arrays (Msun/h, comoving Mpc/h, km/s) plus per-subhalo host-total mass."""
    mu,lu=float(_d[run+"_mu"]),float(_d[run+"_lu"]); g=lambda k:_d[f"{run}_{k}"]
    H=g("HostHaloId"); Mb=g("Mbound").astype(float)*mu; ok=H>=0
    tot=np.bincount(H[ok],weights=Mb[ok],minlength=max(H.max()+1,1)); nsat=np.bincount(H[ok&(g("Rank")>0)],minlength=len(tot))
    Mhost=np.where(ok,tot[np.where(ok,H,0)],Mb); Nsat=np.where(ok,nsat[np.where(ok,H,0)],0)
    j=np.linalg.norm(g("SpecificAngularMomentum"),axis=1)
    return dict(rank=g("Rank"),nb=g("Nbound"),Mb=Mb,Mhost=Mhost,Nsat=Nsat,pos=g("ComovingMostBoundPosition")*lu,
        vmax=g("VmaxPhysical"),vpeak=g("LastMaxVmaxPhysical"),rmax=g("RmaxComoving")*lu,rhalf=g("RHalfComoving")*lu,
        r200=g("BoundR200CritComoving")*lu,m200=g("BoundM200Crit").astype(float)*mu,j=j,
        T_U=g("SpecificSelfKineticEnergy")/np.abs(g("SpecificSelfPotentialEnergy")),host=H)
def kpc_phys(x_comoving_mpch): return x_comoving_mpch*1000.0/(h*(1+z))   # comoving Mpc/h -> physical kpc

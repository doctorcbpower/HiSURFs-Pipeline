import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from common import *
G=4.30091e-9; rho_c=5.0217e12                       # Mpc km^2/s^2/Msun ; critical density at z=4 [Msun/Mpc^3] (SWIFT header: 502.17e10)
fig,ax=plt.subplots(1,3,figsize=(16,5),sharey=False)
R=np.logspace(0.0,2.6,50)                           # kpc
def guide(a):
    for f,ls in ((300,':'),(1000,'-.'),(3000,'--')):  # mean density inside Rmax, in units of rho_crit(z=4)
        V=(R/1e3)*np.sqrt(4*np.pi*G*f*rho_c/3); a.plot(R,V,c='gray',ls=ls,lw=1,label=f"<rho(<Rmax)> = {f} rho_c(z=4)")
stats={}
for a,run in zip(ax[:2],("N128","N512")):
    d=load(run); c=d["rank"]==0; s=~c
    x=kpc_phys(d["rmax"]); y=d["vmax"]
    hb=a.hexbin(x[c],y[c],gridsize=60,xscale='log',yscale='log',bins='log',norm=LogNorm(),cmap='Blues',mincnt=1,extent=(0.0,2.6,np.log10(15),np.log10(500)))
    a.scatter(x[s],y[s],s=3 if run=="N512" else 10,c='C3',alpha=0.15 if run=="N512" else 0.7,lw=0,label=f"satellites (n={s.sum()})")
    for k,ls in ((1,':'),(3,'-')): a.axvline(kpc_phys(SOFT[run])*k,c='k',ls=ls,lw=0.8)
    a.text(kpc_phys(SOFT[run])*1.05,430,"1 and 3 softening lengths",fontsize=7,rotation=90,va='top')
    guide(a); a.set_xlim(1,400); a.set_ylim(15,500); a.set_xlabel("Rmax  [physical kpc]"); a.set_ylabel("Vmax  [km/s]")
    a.set_title(f"{run}: centrals (n={c.sum()}) and satellites"); plt.colorbar(hb,ax=a,label="centrals per hexagon")
    stats[run]=(x,y,c)
ax[0].legend(fontsize=7,loc='upper left')
# (c) median Vmax versus Rmax, centrals and satellites, both runs
bins=np.logspace(0.1,2.4,16)
for run,col in (("N128","C1"),("N512","C0")):
    x,y,c=stats[run]
    for sel,ls,lab in ((c,'-','centrals'),(~c,'--','satellites')):
        mid=[];med=[];lo=[];hi=[]
        for a_,b_ in zip(bins[:-1],bins[1:]):
            s=sel&(x>=a_)&(x<b_)
            if s.sum()>=8: mid.append(np.sqrt(a_*b_)); q=np.percentile(y[s],[16,50,84]); lo.append(q[0]);med.append(q[1]);hi.append(q[2])
        ax[2].plot(mid,med,ls,c=col,label=f"{run} {lab}")
        if lab=="centrals": ax[2].fill_between(mid,lo,hi,color=col,alpha=0.15)
guide(ax[2]); ax[2].set_xscale('log'); ax[2].set_yscale('log'); ax[2].set_xlim(1,400); ax[2].set_ylim(15,500)
ax[2].set_xlabel("Rmax  [physical kpc]"); ax[2].set_ylabel("median Vmax [km/s]"); ax[2].legend(fontsize=7); ax[2].set_title("Median relation (band: 16-84% of centrals)")
fig.suptitle("z=4: Vmax against Rmax from HBT-HERONS (Nbound >= 20)",y=0.995); plt.tight_layout(); plt.savefig("fig2_vmax_rmax.png",dpi=130)
# numbers: medians at fixed Rmax for centrals
for r0 in (10,20,40,80):
    out=[]
    for run in ("N128","N512"):
        x,y,c=stats[run]; s=c&(x>r0/1.25)&(x<r0*1.25); out.append((s.sum(),np.median(y[s]) if s.sum()>3 else np.nan))
    print("Rmax~%d kpc  N128 n=%d Vmax=%.0f | N512 n=%d Vmax=%.0f"%(r0,*out[0],*out[1]))
for run in ("N128","N512"):
    x,y,c=stats[run]; print(run,"median Rmax centrals %.1f kpc, satellites %.1f kpc; softening %.2f kpc phys"%(np.median(x[c]),np.median(x[~c]),kpc_phys(SOFT[run])))

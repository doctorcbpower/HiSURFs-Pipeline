# Match each N512 central (host mass > 1.5e11) to the nearest N128 central (same ICs phases) and compare structural properties.
import numpy as np
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.ticker import LogFormatterSciNotation
from common import *
G=4.30091e-9
d1,d5=load("N128"),load("N512"); c1=np.where(d1["rank"]==0)[0]; c5=np.where(d5["rank"]==0)[0]
p1=d1["pos"][c1]%Lbox; p5=d5["pos"][c5]%Lbox; t=cKDTree(p1,boxsize=Lbox)
cand=np.where(d5["Mhost"][c5]>1.5e11)[0]
dist,idx=t.query(p5[cand],k=1,distance_upper_bound=0.3)
ok=np.isfinite(dist); ok[ok]&=(d1["Mhost"][c1][idx[ok]]/d5["Mhost"][c5][cand[ok]]>0.4)&(d1["Mhost"][c1][idx[ok]]/d5["Mhost"][c5][cand[ok]]<2.5)
i5=c5[cand[ok]]; i1=c1[idx[ok]]; dd=dist[ok]
u,first=np.unique(i1,return_index=True)                      # one N512 halo per N128 halo: keep the closest
best={}
for a,b,x in zip(i5,i1,dd):
    if b not in best or x<best[b][1]: best[b]=(a,x)
i1=np.array(list(best.keys())); i5=np.array([best[b][0] for b in i1])
print("N512 centrals with Mhost>1.5e11: %d ; matched one-to-one: %d (%.0f%%); median separation %.3f Mpc/h"%(len(cand),len(i1),100*len(i1)/len(cand),np.median([best[b][1] for b in i1])))
props=[("Mb","central bound mass [Msun/h]",1),("Mhost","host total bound mass [Msun/h]",1),("vmax","Vmax [km/s]",1),("vpeak","Vpeak [km/s]",1),
       ("rmax","Rmax [phys kpc]",0),("rhalf","half-mass radius [phys kpc]",0),("j","|specific angular momentum| [HBT units]",1),("T_U","T/|U| of bound particles",1)]
fig,ax=plt.subplots(2,4,figsize=(18,9),constrained_layout=True); mh=np.log10(d5["Mhost"][i5])
for a,(k,lab,_) in zip(ax.flat,props):
    x=d5[k][i5]; y=d1[k][i1]
    if k in("rmax","rhalf"): x,y=kpc_phys(x),kpc_phys(y)
    sc=a.scatter(x,y,c=mh,s=9,cmap='viridis',vmin=11.2,vmax=12.4)
    allv=np.concatenate([x,y]); lo,hi=np.percentile(allv,0.3)*0.85,np.percentile(allv,99.7)*1.15; a.plot([lo,hi],[lo,hi],'k--',lw=0.8)
    a.set_xscale('log'); a.set_yscale('log'); a.set_xlim(lo,hi); a.set_ylim(lo,hi); a.set_xlabel("N512"); a.set_ylabel("N128"); a.xaxis.set_minor_formatter(LogFormatterSciNotation(minor_thresholds=(0.7,0.15))); a.yaxis.set_minor_formatter(LogFormatterSciNotation(minor_thresholds=(2,0.4))); a.set_title(lab,fontsize=10)
    r=np.log10(y/x); a.text(0.04,0.93,"median N128/N512 = %.2f\nscatter (16-84%%) %.2f dex"%(10**np.median(r),np.diff(np.percentile(r,[16,84]))[0]/2),transform=a.transAxes,fontsize=8,va='top',bbox=dict(fc='w',alpha=.8,lw=0))
    print("%-6s median ratio %.3f  half-width(16-84) %.3f dex"%(k,10**np.median(r),np.diff(np.percentile(r,[16,84]))[0]/2))
fig.colorbar(sc,ax=ax,label="log10 host mass in N512 [Msun/h]",shrink=0.8,pad=0.01); fig.get_layout_engine().set(wspace=0.06,hspace=0.1)
fig.suptitle("z=4: structural properties of cross-matched central subhaloes, N128 against N512 (dashed: 1:1)")
plt.savefig("fig3_matched_properties.png",dpi=130)
# resolution-dependence: ratio vs host mass for a few properties
fig,ax=plt.subplots(1,2,figsize=(12,4.3)); mbins=np.logspace(11.2,12.4,6); X=np.sqrt(mbins[1:]*mbins[:-1]); hm=d5["Mhost"][i5]
for k,lab in (("Mb","Mbound"),("Mhost","M host"),("vmax","Vmax"),("vpeak","Vpeak"),("rmax","Rmax"),("rhalf","R half"),("j","|j|"),("T_U","T/|U|")):
    y=[np.median(d1[k][i1][(hm>=a)&(hm<b)]/d5[k][i5][(hm>=a)&(hm<b)]) for a,b in zip(mbins[:-1],mbins[1:])]
    (ax[0] if k in("Mb","Mhost","vmax","vpeak") else ax[1]).semilogx(X,y,'o-',label=lab)
for a in ax: a.axhline(1,c='gray',ls='--'); a.set_xlabel("host mass in N512 [Msun/h]"); a.set_ylabel("median N128 / N512"); a.legend(fontsize=8)
ax[0].set_title("Masses and velocities"); ax[1].set_title("Sizes, angular momentum, energy ratio")
n=[((hm>=a)&(hm<b)).sum() for a,b in zip(mbins[:-1],mbins[1:])]; print("counts per host-mass bin",n)
plt.tight_layout(); plt.savefig("fig3b_ratio_vs_mass.png",dpi=130)
# how many matched objects have Rmax pinned at ~ the softening length?
for run,d,i in (("N128",d1,i1),("N512",d5,i5)):
    x=d["rmax"][i]/SOFT[run]; print(run,"matched centrals with Rmax < 1.5 softening: %.1f%%, < 3 softening: %.1f%%"%(100*(x<1.5).mean(),100*(x<3).mean()))

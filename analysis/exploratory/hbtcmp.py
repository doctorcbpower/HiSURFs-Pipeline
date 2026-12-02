import os
import json, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
d=json.load(open(os.path.join(os.environ.get("HISURFS_DATA","."),"hbt_compare/hbt_summary.json")))
edges=np.array(d["edges"]); mid=np.sqrt(edges[1:]*edges[:-1]); R=d["runs"]
h=0.6751; V=(74.06310176*h)**3; dl=np.log10(edges[1:]/edges[:-1])
def series(run,key):
    r=R[run]; i=sorted(int(k) for k in r)
    return np.array([r[str(k)]["z"] for k in i]),np.array([r[str(k)][key] for k in i]),np.array(i)
print("N128 outputs",len(R["N128"]),"N512 outputs",len(R["N512"]),"last N512",max(int(k) for k in R["N512"]))
fig,ax=plt.subplots(2,2,figsize=(12,9))
for run,c in (("N128","C1"),("N512","C0")):
    z,n,_=series(run,"ncen20"); ax[0,0].semilogy(z,n,c=c,label=f"{run} centrals, Nbound>=20")
    z,n,_=series(run,"nsat20"); ax[0,0].semilogy(z,np.maximum(n,0.5),c=c,ls='--',label=f"{run} satellites")
ax[0,0].invert_xaxis(); ax[0,0].set_xlabel("z"); ax[0,0].set_ylabel("number of subhaloes"); ax[0,0].legend(fontsize=8); ax[0,0].set_title("Resolved subhaloes (>=20 bound particles)")
# number density above fixed central mass thresholds
cols={1e11:'C2',3e11:'C3',1e12:'C4'}
for run,ls in (("N128","--"),("N512","-")):
    r=R[run]; ii=sorted(int(k) for k in r)
    z=np.array([r[str(k)]["z"] for k in ii])
    for Mt,c in cols.items():
        sel=mid>=Mt   # bins above threshold (bin mid)
        n=np.array([np.sum(np.array(r[str(k)]["hist_cen"])[sel]) for k in ii])/V
        ax[0,1].semilogy(z,n,c=c,ls=ls,label=(f"M>{Mt:.0e} {run}" ))
ax[0,1].invert_xaxis(); ax[0,1].set_xlabel("z"); ax[0,1].set_ylabel("n(>M) of central subhaloes [(Mpc/h)^-3]"); ax[0,1].legend(fontsize=7,ncol=2); ax[0,1].set_title("Cumulative central-subhalo density (HBT bound mass)")
# ratio N128/N512 of cumulative density at the thresholds
for Mt,c in cols.items():
    sel=mid>=Mt
    def n(run):
        r=R[run]; ii=sorted(set(int(k) for k in R["N128"])&set(int(k) for k in R["N512"]))
        return np.array([r[str(k)]["z"] for k in ii]),np.array([np.sum(np.array(r[str(k)]["hist_cen"])[sel]) for k in ii])
    z,a=n("N128"); _,b=n("N512")
    ok=(a>=10)&(b>=10)
    ax[1,0].plot(z[ok],a[ok]/b[ok],c=c,label=f"M>{Mt:.0e} Msun/h")
ax[1,0].invert_xaxis(); ax[1,0].axhline(1,c='gray',ls='--'); ax[1,0].set_ylim(0.8,2.6); ax[1,0].set_xlabel("z"); ax[1,0].set_ylabel("N128 / N512 (>=10 haloes in each)"); ax[1,0].legend(fontsize=8); ax[1,0].set_title("Central-subhalo counts at fixed bound mass")
# mass functions of centrals at selected outputs
for i,col in ((120,'C0'),(100,'C2'),(80,'C3'),(60,'C4')):
    for run,ls,mk in (("N512","-",'o'),("N128","--",'s')):
        if str(i) not in R[run]: continue
        hc=np.array(R[run][str(i)]["hist_cen"]); z=R[run][str(i)]["z"]
        ok=hc>0
        ax[1,1].loglog(mid[ok],hc[ok]/V/dl[ok],ls=ls,c=col,marker=mk,ms=2,lw=1,label=f"{run} z={z:.2f}" )
ax[1,1].set_xlabel("central subhalo bound mass [Msun/h]"); ax[1,1].set_ylabel("dn/dlog10M [(Mpc/h)^-3 dex^-1]"); ax[1,1].legend(fontsize=7,ncol=2); ax[1,1].set_title("Central-subhalo mass function (HBT)")
ax[1,1].set_ylim(1e-6,10)
plt.tight_layout(); plt.savefig("hbt_N128_vs_N512.png",dpi=130)
# numbers
for i in (30,60,90,120):
    a=R["N128"][str(i)]; b=R["N512"][str(i)]
    print(i,"z=%.2f"%a["z"],"cen20 N128 %d N512 %d | sat20 %d %d | mmax %.3g %.3g"%(a["ncen20"],b["ncen20"],a["nsat20"],b["nsat20"],a["mmax"],b["mmax"]))
a=R["N128"]["125"]; print("N128 z=4: cen20",a["ncen20"],"sat20",a["nsat20"],"mmax %.3g"%a["mmax"])

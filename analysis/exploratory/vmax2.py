import os
import numpy as np
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
d=np.load(os.path.join(os.environ.get("HISURFS_DATA","."),"hbt_compare/vmax120.npz")); L=50.0
def get(r,sel):
    m=sel(d[r+"_rank"]); return {k:d[r+"_"+k][m] for k in ("pos","vmax","vpeak","rmax","m200","mb")}
c1,c5=get("N128",lambda x:x==0),get("N512",lambda x:x==0)
s1,s5=get("N128",lambda x:x>0),get("N512",lambda x:x>0)
t1=cKDTree(c1["pos"]%L,boxsize=L)
sel=np.where(c5["vmax"]>115)[0]
dist,idx=t1.query(c5["pos"][sel]%L,distance_upper_bound=0.25)
ok=np.isfinite(dist); j=sel[ok]; k=idx[ok]
print("matched",ok.sum(),"of",len(sel))
v5,v1=c5["vmax"][j],c1["vmax"][k]; p5,p1=c5["vpeak"][j],c1["vpeak"][k]
m5,m1=c5["m200"][j],c1["m200"][k]
fig,ax=plt.subplots(1,3,figsize=(15,4.2))
vb=[(115,140),(140,170),(170,210),(210,270),(270,400)]; X=[];Y=[];Yp=[]
for a,b in vb:
    q=(v5>=a)&(v5<b); X.append(np.sqrt(a*b)); Y.append(np.median(v1[q]/v5[q])); Yp.append(np.median(p1[q]/p5[q]))
    print("Vmax512 %d-%d n=%d  Vmax ratio %.3f  Vpeak ratio %.3f"%(a,b,q.sum(),Y[-1],Yp[-1]))
ax[0].semilogx(X,Y,'o-',label="Vmax"); ax[0].semilogx(X,Yp,'s-',label="Vpeak (LastMaxVmax)")
ax[0].axhline(1,c='gray',ls='--'); ax[0].set_ylim(0.7,1.3); ax[0].set_xlabel("Vmax, N512 [km/s]"); ax[0].set_ylabel("median N128 / N512"); ax[0].legend(); ax[0].set_title("Matched centrals, z=4.16")
ax[1].loglog(v5,v1,'.',ms=3,alpha=.5); lim=[100,420]; ax[1].plot(lim,lim,'k--'); ax[1].set_xlabel("Vmax N512 [km/s]"); ax[1].set_ylabel("Vmax N128 [km/s]"); ax[1].set_title("One point per matched halo")
bins=np.logspace(np.log10(20),np.log10(400),30); V=np.sqrt(bins[1:]*bins[:-1]); box=L**3  # (Mpc/h)^3
for nm,c,s,mk in (("N512",c5,s5,'-'),("N128",c1,s1,'--')):
    for lab,dd,col in (("all",np.concatenate([c["vmax"],s["vmax"]]),None),("centrals",c["vmax"],None)):
        if lab=="all":
            h=np.histogram(dd,bins)[0]; n=np.cumsum(h[::-1])[::-1]/box
            ax[2].loglog(V,n,mk,label=f"{nm} centrals+satellites")
ax[2].set_xlabel("Vmax [km/s]"); ax[2].set_ylabel("n(>Vmax) [(Mpc/h)$^{-3}$]"); ax[2].legend(fontsize=8); ax[2].set_title("Vmax function"); ax[2].set_ylim(1e-6,10)
plt.tight_layout(); plt.savefig("vmax_compare.png",dpi=130)
# where does N128 stop being complete in Vmax? ratio of N128/N512 counts
h5_=np.histogram(np.concatenate([c5["vmax"],s5["vmax"]]),bins)[0]; h1_=np.histogram(np.concatenate([c1["vmax"],s1["vmax"]]),bins)[0]
for v,a,b in zip(V,h1_,h5_): 
    if b>0 and 60<v<250: print("V=%.0f  N128/N512 counts %.2f (%d/%d)"%(v,a/b,a,b))

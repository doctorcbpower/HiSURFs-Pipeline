import os
import numpy as np
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
L=50.0; E={"N128":0.015625*0.6751,"N512":0.0057861*0.6751}   # comoving Plummer softening, Mpc/h
d=np.load(os.path.join(os.environ.get("HISURFS_DATA","."),"hbt_compare/vmax125.npz"))
fig,ax=plt.subplots(1,3,figsize=(15,4.2))
# (a) Rmax/eps for centrals vs satellites, both runs
for run,ls in (("N512","-"),("N128","--")):
    for lab,sel,c in (("centrals",d[run+"_rank"]==0,"C0"),("satellites",d[run+"_rank"]>0,"C3")):
        x=d[run+"_rmax"][sel]/E[run]
        h,b=np.histogram(np.log10(x),bins=np.linspace(-0.5,2.5,40)); ax[0].step(0.5*(b[1:]+b[:-1]),h/h.sum(),ls,color=c,label=f"{run} {lab}")
        print(run,lab,"N=%d  frac Rmax>3eps %.2f  >5eps %.2f  >10eps %.2f"%(sel.sum(),(x>3).mean(),(x>5).mean(),(x>10).mean()))
for v in (3,5): ax[0].axvline(np.log10(v),c='gray',ls=':')
ax[0].set_xlabel("log10 (Rmax / softening)"); ax[0].set_ylabel("fraction of subhaloes (Nbound>=20)"); ax[0].legend(fontsize=7); ax[0].set_title("z=4.0: is Vmax resolved?")
# (b) matched centrals: M200 and Vmax vs mass, z=4
def cen(run): m=d[run+"_rank"]==0; return {k:d[run+"_"+k][m] for k in ("pos","vmax","vpeak","rmax","m200","mb")}
c1,c5=cen("N128"),cen("N512"); t=cKDTree(c1["pos"]%L,boxsize=L)
sel=np.where(c5["m200"]>2e11)[0]; dist,idx=t.query(c5["pos"][sel]%L,distance_upper_bound=0.25); ok=np.isfinite(dist); j=sel[ok]; k=idx[ok]
print("matched centrals",ok.sum(),"of",len(sel))
mb=[(2e11,4e11),(4e11,8e11),(8e11,1.6e12),(1.6e12,4e12)]; X=[]; R=dict(m200=[],vmax=[],vpeak=[],mb=[]); S=dict(m200=[],vmax=[],vpeak=[],mb=[])
for a,b in mb:
    q=(c5["m200"][j]>=a)&(c5["m200"][j]<b); X.append(np.sqrt(a*b))
    for key in R:
        r=c1[key][k][q]/c5[key][j][q]; R[key].append(np.median(r)); S[key].append(np.percentile(r,[16,84]))
    print("M200_512 %.1e-%.1e n=%3d  M200 %.3f  Mbound %.3f  Vmax %.3f  Vpeak %.3f"%(a,b,q.sum(),R["m200"][-1],R["mb"][-1],R["vmax"][-1],R["vpeak"][-1]))
for key,lab in (("m200","M200 (bound)"),("mb","Mbound"),("vmax","Vmax"),("vpeak","Vpeak")):
    ax[1].semilogx(X,R[key],'o-',label=lab)
ax[1].axhline(1,c='gray',ls='--'); ax[1].set_ylim(0.8,1.4); ax[1].set_xlabel("M200 in N512 [Msun/h]"); ax[1].set_ylabel("median N128 / N512"); ax[1].legend(fontsize=8); ax[1].set_title("Matched centrals, z=4.0")
# (c) Vmax ratio vs Rmax128/eps128 for matched centrals with V>150
q=(c5["vmax"][j]>150); r=c1["vmax"][k][q]/c5["vmax"][j][q]; x=c1["rmax"][k][q]/E["N128"]
bb=np.logspace(np.log10(max(x.min(),1)),np.log10(x.max()),7)
xm=[];ym=[]
for a,b in zip(bb[:-1],bb[1:]):
    s=(x>=a)&(x<b)
    if s.sum()>8: xm.append(np.sqrt(a*b)); ym.append(np.median(r[s]))
ax[2].semilogx(x,r,'.',ms=3,alpha=.4); ax[2].semilogx(xm,ym,'ko-'); ax[2].axhline(1,c='gray',ls='--'); ax[2].set_ylim(0.6,1.6)
ax[2].set_xlabel("Rmax(N128) / softening(N128)"); ax[2].set_ylabel("Vmax N128 / N512"); ax[2].set_title("Matched centrals, Vmax>150 km/s")
print("Vmax ratio vs Rmax/eps128:",[(round(a,1),round(b,3)) for a,b in zip(xm,ym)])
plt.tight_layout(); plt.savefig("vmax_resolution.png",dpi=130)

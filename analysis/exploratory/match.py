import os
import numpy as np
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
d=np.load(os.path.join(os.environ.get("HISURFS_DATA","."),"hbt_compare/match120.npz"))
L=50.0
p1,m1,n1=d["N128_pos"],d["N128_m"],d["N128_n"]
p5,m5,n5=d["N512_pos"],d["N512_m"],d["N512_n"]
print("N128 centrals",len(m1),"N512",len(m5),"pos range",p1.min(),p1.max(),p5.min(),p5.max())
t=cKDTree(p5%L,boxsize=L)
dist,idx=t.query(p1%L,k=3)
# nearest N512 central; require distance < 0.35 Mpc/h (2x N128 softening-ish) 
rad=0.5
best=np.full(len(m1),-1); bd=np.full(len(m1),np.inf)
for j in range(len(m1)):
    cand=[(dist[j,k],idx[j,k]) for k in range(3) if dist[j,k]<rad]
    if cand:
        # among close candidates take the most massive (the same halo may be split/sub-structure)
        k=max(cand,key=lambda c:m5[c[1]])[1]; best[j]=k; bd[j]=dist[j][list(idx[j]).index(k)]
ok=best>=0
print("matched within %.2f Mpc/h: %d of %d (%.1f%%)"%(rad,ok.sum(),len(m1),100*ok.mean()))
r=m1[ok]/m5[best[ok]]
bins=np.logspace(np.log10(1e11),np.log10(3e12),9)
mid=np.sqrt(bins[1:]*bins[:-1])
med=[];lo=[];hi=[];cnt=[]
for a,b in zip(bins[:-1],bins[1:]):
    s=(m1[ok]>=a)&(m1[ok]<b)
    if s.sum()>=3: med.append(np.median(r[s]));lo.append(np.percentile(r[s],16));hi.append(np.percentile(r[s],84));cnt.append(s.sum())
    else: med.append(np.nan);lo.append(np.nan);hi.append(np.nan);cnt.append(s.sum())
for a,b,m,c in zip(bins[:-1],bins[1:],med,cnt): print("M128 %.2g-%.2g: median M128/M512 = %.3f (n=%d)"%(a,b,m,c))
# completeness: fraction of N512 centrals above a mass that have an N128 counterpart
t1=cKDTree(p1%L,boxsize=L)
d5,i5=t1.query(p5%L)
for Mt in (1.5e11,3e11,1e12):
    s=m5>Mt; print("N512 centrals >%.1g: %d, with N128 central within %.2f: %.1f%%"%(Mt,s.sum(),rad,100*(d5[s]<rad).mean()))
fig,ax=plt.subplots(1,3,figsize=(15,4.4))
ax[0].loglog(m5[best[ok]],m1[ok],'.',ms=3,alpha=.5); xx=np.array([8e10,4e12]); ax[0].plot(xx,xx,'k--'); ax[0].set_xlabel("N512 bound mass [Msun/h]"); ax[0].set_ylabel("matched N128 bound mass"); ax[0].set_title("Matched centrals, output 120 (z=4.16)")
ax[1].semilogx(mid,med,'ko-'); ax[1].fill_between(mid,lo,hi,alpha=.25,color='gray'); ax[1].axhline(1,c='gray',ls='--'); ax[1].set_ylim(0.5,1.5); ax[1].set_xlabel("N128 bound mass [Msun/h]"); ax[1].set_ylabel("M128 / M512 (median, 16-84%)")
ax[2].hist(bd[ok],bins=30,color='C0'); ax[2].set_xlabel("separation of matched pair [Mpc/h]"); ax[2].set_ylabel("count")
plt.tight_layout(); plt.savefig("match120.png",dpi=130)

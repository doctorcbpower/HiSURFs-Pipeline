import os
import numpy as np
from scipy.spatial import cKDTree
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
d=np.load(os.path.join(os.environ.get("HISURFS_DATA","."),"hbt_compare/match120_host.npz")); L=50.0
P1,c1,h1,s1=d["N128_pos"]%L,d["N128_mcen"],d["N128_mhost"],d["N128_nsub"]
P5,c5,h5,s5=d["N512_pos"]%L,d["N512_mcen"],d["N512_mhost"],d["N512_nsub"]
t1=cKDTree(P1,boxsize=L)
sel=np.where(c5>1.5e11)[0]
rows=[]
for j in sel:
    ids=[k for k in t1.query_ball_point(P5[j],r=0.3) if 0.4*h5[j]<h1[k]<2.5*h5[j]]
    if not ids: continue
    dd=[np.linalg.norm(((P1[k]-P5[j]+L/2)%L)-L/2) for k in ids]; k=ids[int(np.argmin(dd))]
    rows.append((h5[j],c5[j],h1[k],c1[k],s5[j],s1[k]))
r=np.array(rows)
print("matched",len(r),"of",len(sel))
bins=[(1.5e11,2.5e11),(2.5e11,4e11),(4e11,7e11),(7e11,1.2e12),(1.2e12,3e12)]
out=[]
for a,b in bins:
    q=(r[:,0]>=a)&(r[:,0]<b)
    cen=np.median(r[q,3]/r[q,1]); host=np.median(r[q,2]/r[q,0]); sub512=np.mean(1-r[q,1]/r[q,0]); sub128=np.mean(1-r[q,3]/r[q,2])
    out.append((np.sqrt(a*b),cen,host,sub512,sub128,q.sum()))
    print("M_host512 %.2g-%.2g: n=%3d | central M128/M512 %.3f | host-total M128/M512 %.3f | mass in satellites: N512 %.1f%%, N128 %.1f%%"%(a,b,q.sum(),cen,host,100*sub512,100*sub128))
o=np.array(out)
fig,ax=plt.subplots(1,2,figsize=(10,4.2))
ax[0].semilogx(o[:,0],o[:,1],'o-',label="central bound mass M128/M512"); ax[0].semilogx(o[:,0],o[:,2],'s-',label="host total (central + satellites)")
ax[0].axhline(1,c='gray',ls='--'); ax[0].set_ylim(0.9,1.4); ax[0].set_xlabel("host mass, N512 [Msun/h]"); ax[0].set_ylabel("median ratio N128 / N512"); ax[0].legend(fontsize=8); ax[0].set_title("Same haloes, z=4.16 (output 120)")
ax[1].semilogx(o[:,0],100*o[:,3],'o-',label="N512"); ax[1].semilogx(o[:,0],100*o[:,4],'s-',label="N128"); ax[1].set_xlabel("host mass, N512 [Msun/h]"); ax[1].set_ylabel("mass in satellites [% of host total]"); ax[1].legend(); ax[1].set_title("Satellite mass fraction")
plt.tight_layout(); plt.savefig("host_vs_central.png",dpi=130)

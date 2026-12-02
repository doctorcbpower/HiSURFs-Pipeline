import os
import numpy as np, h5py
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
B=os.environ.get("HISURFS_DATA",".")
h=0.6751; L=74.06310176   # Mpc
V=L**3
out={}
for n,N in (("N128",128),("N512",512)):
    f=h5py.File(f"{B}/{n}/fof_output_0125.hdf5")
    M=f["Groups/Masses"][:]*1e10      # Msun
    S=f["Groups/Sizes"][:]
    mp=np.median(M/S)
    out[n]=(M,S,mp)
    print(n,"groups",len(M),"particle mass %.4g Msun (%.4g Msun/h)"%(mp,mp*h),"largest",M.max()/h,"Msun/h, min size",S.min(),"max size",S.max())
    # timesteps
    d=[]
    for line in open(f"{B}/{n}/timesteps.txt"):
        if line.startswith('#') or not line.strip(): continue
        t=line.split()
        d.append([float(x) for x in t[:15]])
    d=np.array(d); out[n+"_ts"]=d
    wall=d[:,12]/1e3
    print("  steps",len(d),"total wall %.2f h"%(wall.sum()/3600),"first-output a-range",d[0,2],d[-1,2])
    print("  wall/step: median %.1f s, max %.1f s; steps with all particles active: %d"%(np.median(wall),wall.max(),(d[:,8]==N**3).sum()))
    # steps before z=30
    pre=d[:,3]>30
    print("  steps with z>30: %d (%.2f h); z in 30..4: %d (%.2f h)"%(pre.sum(),wall[pre].sum()/3600,(~pre).sum(),wall[~pre].sum()/3600))

fig,ax=plt.subplots(1,3,figsize=(15,4.3))
bins=np.logspace(8.5,13.5,26)
for n,c in (("N128","C1"),("N512","C0")):
    M,S,mp=out[n]
    Mh=M*h
    cnt,e=np.histogram(Mh,bins=bins)
    mid=np.sqrt(e[1:]*e[:-1]); dlog=np.log10(e[1:]/e[:-1])
    phi=cnt/(V*h**3)/dlog      # (Mpc/h)^-3 per dex
    err=np.sqrt(np.maximum(cnt,1))/(V*h**3)/dlog
    ok=cnt>0
    ax[0].errorbar(mid[ok],phi[ok],yerr=err[ok],fmt='o-',c=c,ms=3,label=f"{n} (m_p={mp*h:.2g} Msun/h)")
    out[n+"_phi"]=(mid,phi,cnt)
    ax[0].axvline(20*mp*h,c=c,ls=':',lw=1)
ax[0].set_xscale('log'); ax[0].set_yscale('log'); ax[0].set_xlabel("FoF mass [Msun/h]"); ax[0].set_ylabel("dn/dlog10 M [(Mpc/h)^-3 dex^-1]"); ax[0].set_title("FoF mass function, z=4"); ax[0].legend(fontsize=8)
m1,p1,c1=out["N128_phi"]; m2,p2,c2=out["N512_phi"]
ok=(c1>=10)&(c2>=10)
ax[1].semilogx(m1[ok],p1[ok]/p2[ok],'ko-',ms=3)
ax[1].axhline(1,c='gray',ls='--'); ax[1].set_ylim(0.5,1.5)
ax[1].set_xlabel("FoF mass [Msun/h]"); ax[1].set_ylabel("N128 / N512"); ax[1].set_title("Ratio where both have >=10 groups")
print("ratio:",[(f"{m:.2g}",round(r,3)) for m,r in zip(m1[ok],(p1/p2)[ok])])
for n,c in (("N128","C1"),("N512","C0")):
    d=out[n+"_ts"]; ax[2].semilogy(d[:,3],d[:,12]/1e3,'.',c=c,ms=2,label=n)
ax[2].invert_xaxis(); ax[2].set_xscale('log'); ax[2].set_xlabel("z"); ax[2].set_ylabel("wall-clock per step [s]"); ax[2].legend(); ax[2].set_title("Cost per step")
plt.tight_layout(); plt.savefig("n128_vs_n512.png",dpi=130)

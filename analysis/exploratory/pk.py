import os
import numpy as np, camb
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

h=0.6751; Om=0.3121; Ob=0.0491; ns=0.9653; s8=0.8150
def lin(zs):
    pars=camb.CAMBparams()
    pars.set_cosmology(H0=100*h, ombh2=Ob*h*h, omch2=(Om-Ob)*h*h, mnu=0, omk=0)
    pars.InitPower.set_params(ns=ns, As=2.1e-9)
    pars.set_matter_power(redshifts=[0.0]+list(zs), kmax=60)
    res=camb.get_results(pars)
    s=res.get_sigma8()[-1]            # sigma8 at z=0 (redshifts sorted descending internally)
    return res, (s8/s)**2
res,norm=lin([99.0])
k=np.logspace(-2,1.5,400)
kh,zz,pk=res.get_matter_power_spectrum(minkh=k[0]/h,maxkh=k[-1]/h,npoints=400)
# camb returns kh in h/Mpc and P in (Mpc/h)^3, redshifts ascending in zz
iz=list(zz).index(99.0)
kk=kh*h; PL=pk[iz]*norm/h**3          # k in 1/Mpc, P in Mpc^3
V=74.06310176**3
def load(f):
    d=np.loadtxt(f); return d[:,0],d[:,1],d[:,2]
fig,ax=plt.subplots(1,2,figsize=(11,4.2))
for f,N,c in ((os.path.join(os.environ.get("HISURFS_DATA","."),"L50_N128_swift.pk"),128,"C1"),(os.path.join(os.environ.get("HISURFS_DATA","."),"L50_N512_swift.pk"),512,"C0")):
    kd,P,nm=load(f); Pn=V/N**3
    kny=np.pi*N/74.06310176
    raw=P+Pn
    PLi=np.interp(kd,kk,PL)
    ax[0].loglog(kd,np.abs(P),'.-',c=c,alpha=.5,label=f"N={N}: as measured |P| (shot-noise subtracted)")
    ax[0].loglog(kd,raw,'-',c=c,label=f"N={N}: P + V/N")
    ax[1].semilogx(kd,raw/PLi,'-',c=c,label=f"N={N} (P+V/N)/linear")
    ax[1].axvline(kny,c=c,ls=':',lw=1)
    print(N,"V/N=%.4g"%Pn,"kNy=%.2f"%kny)
    for kt in (0.12,0.29,0.55,1.0,2.0,5.0):
        i=np.argmin(abs(kd-kt)); print("  k=%.2f P=%.4g raw=%.4g lin=%.4g ratio=%.3f nm=%d"%(kd[i],P[i],raw[i],PLi[i],raw[i]/PLi[i],nm[i]))
ax[0].loglog(kk,PL,'k--',label="linear (CAMB), z=99")
ax[0].set_xlim(0.08,30); ax[0].set_ylim(1e-5,10)
ax[0].set_xlabel("k [1/Mpc]"); ax[0].set_ylabel("P [Mpc^3]"); ax[0].legend(fontsize=7)
ax[1].axhline(1,c='k',ls='--'); ax[1].set_ylim(0,3); ax[1].set_xlabel("k [1/Mpc]"); ax[1].set_ylabel("measured / linear"); ax[1].legend(fontsize=8)
plt.tight_layout(); plt.savefig("ic_pk_check.png",dpi=130)

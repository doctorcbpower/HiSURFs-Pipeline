import os
import numpy as np, h5py, warnings
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from astropy.cosmology import FlatLambdaCDM
from hmf import MassFunction

B=os.environ.get("HISURFS_DATA",".")
h=0.6751; L=74.06310176; V=(L*h)**3    # (Mpc/h)^3
cos=FlatLambdaCDM(H0=100*h,Om0=0.3121,Ob0=0.0491,Tcmb0=2.7255)
def fof(n):
    f=h5py.File(f"{B}/{n}/fof_output_0125.hdf5")
    return f["Groups/Masses"][:]*1e10*h, f["Groups/Sizes"][:]      # Msun/h
M5,S5=fof("N512"); M1,S1=fof("N128")
mp5=np.median(M5/S5); mp1=np.median(M1/S1)

def run(model):
    mf=MassFunction(z=4.0,cosmo_model=cos,sigma_8=0.815,n=0.9653,hmf_model=model,
                    Mmin=8.5,Mmax=14.0,dlog10m=0.01,transfer_model="CAMB")
    return mf
models=["Watson_FoF","Jenkins","Angulo","Warren"]
th={}
for m in models:
    try:
        mf=run(m); th[m]=(mf.m,mf.dndlog10m)     # m in Msun/h, dn/dlog10m in (Mpc/h)^-3
        print(m,"ok", mf.mdef)
    except Exception as e: print(m,"failed",e)

def mfunc(M,edges):
    cnt,_=np.histogram(M,bins=edges)
    mid=np.sqrt(edges[1:]*edges[:-1]); dl=np.log10(edges[1:]/edges[:-1])
    return mid,cnt/V/dl,np.sqrt(np.maximum(cnt,1))/V/dl,cnt
nint=np.arange(19.5,60.5,1.0)
ngeo=10**np.arange(np.log10(60.5),np.log10(60.5)+ (13.0-np.log10(60.5*mp5))+0.001,0.05)
edges=np.concatenate([nint,ngeo])*mp5
mid,phi,err,cnt=mfunc(M5,edges)
# Warren (2006) finite-N correction: M_true ~ M_fof (1 - N^-0.6)^-1  -> apply per group
Mc=M5*(1-S5.astype(float)**-0.6)**-1
midc,phic,errc,cntc=mfunc(Mc,edges)
mid1,phi1,err1,cnt1=mfunc(M1,10**np.arange(10.9,13.0+0.001,0.1))
fig,ax=plt.subplots(2,1,figsize=(8,8),sharex=True,gridspec_kw=dict(height_ratios=[2.2,1]))
ok=cnt>0
ax[0].errorbar(mid[ok],phi[ok],yerr=err[ok],fmt="o",c="C0",ms=3,label="N512 FoF (integer N to 60, then 0.05 dex)")
ok1=cnt1>0
ax[0].errorbar(mid1[ok1],phi1[ok1],yerr=err1[ok1],fmt='s',c='C1',ms=4,mfc='none',label="N128 FoF, 0.1 dex")
col={"Watson_FoF":"k","Jenkins":"C2","Angulo":"C3","Warren":"C4"}
for m,(mm,dn) in th.items():
    ax[0].plot(mm,dn,c=col[m],lw=1.2,label=f"hmf: {m}")
    ax[1].plot(mid,np.interp(np.log10(mid),np.log10(mm),dn)**-1*phi,'.-' if False else '-',c=col[m],lw=1,label=m)
ax[0].axvline(20*mp5,c='C0',ls=':'); ax[0].axvline(20*mp1,c='C1',ls=':')
ax[0].set_xscale('log'); ax[0].set_yscale('log'); ax[0].set_xlim(1e9,1.2e13); ax[0].set_ylim(3e-5,5)
ax[0].set_ylabel(r"dn/dlog$_{10}$M  [(Mpc/h)$^{-3}$ dex$^{-1}$]"); ax[0].legend(fontsize=8); ax[0].set_title("FoF (b=0.2) mass function at z=4, SURFS cosmology")
ax[1].axhline(1,c='gray',ls='--'); ax[1].set_ylim(0.5,1.5); ax[1].set_xlabel("M_FoF [Msun/h]"); ax[1].set_ylabel("N512 / hmf"); ax[1].legend(fontsize=7,ncol=4)
plt.tight_layout(); plt.savefig("mf_vs_hmf.png",dpi=130)

# numbers for the text
for m,(mm,dn) in th.items():
    r=phi/np.interp(np.log10(mid),np.log10(mm),dn)
    sel=(mid>20*mp5*5)&(mid<2e12)&(cnt>=20)
    sel_lo=(mid<20*mp5*3)&(mid>20*mp5)
    print(m,"median N512/hmf for 100 particles..2e12 Msun/h: %.3f (16-84%%: %.3f-%.3f); near 20-60 particles: %.3f"%(np.median(r[sel]),*np.percentile(r[sel],[16,84]),np.median(r[sel_lo])))
print("N512 20-particle mass %.3g Msun/h, N128 %.3g"%(20*mp5,20*mp1))
# does Warren correction matter?
r2=phic/np.interp(np.log10(midc),np.log10(th["Watson_FoF"][0]),th["Watson_FoF"][1])
sel_lo=(mid<20*mp5*3)&(mid>20*mp5)
print("Warren-corrected, 20-60 particles, vs Watson_FoF: %.3f"%np.median(r2[sel_lo]))

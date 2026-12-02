import numpy as np, h5py, warnings; warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from astropy.cosmology import FlatLambdaCDM
from hmf import MassFunction
from common import *
V=Lbox**3
cos=FlatLambdaCDM(H0=100*h,Om0=Om,Ob0=0.0491,Tcmb0=2.7255)
th={}
for m in ("Watson_FoF","Jenkins","Angulo"):
    mf=MassFunction(z=z,cosmo_model=cos,sigma_8=0.815,n=0.9653,hmf_model=m,Mmin=8.5,Mmax=14.0,dlog10m=0.01,transfer_model="CAMB"); th[m]=(mf.m,mf.dndlog10m)
def fof(run):
    f=h5py.File(f"{B}/{run}/fof_output_0125.hdf5"); return f["Groups/Masses"][:]*1e10*h, f["Groups/Sizes"][:]
def phi(M,edges):
    c,_=np.histogram(M,bins=edges); mid=np.sqrt(edges[1:]*edges[:-1]); dl=np.log10(edges[1:]/edges[:-1])
    return mid,c/V/dl,np.sqrt(np.maximum(c,1))/V/dl,c
edges=10**np.arange(9.0,13.6,0.1)
fig,ax=plt.subplots(2,2,figsize=(12,9)); col={"N128":"C1","N512":"C0"}
# (a) FoF mass function vs hmf
for run in ("N512","N128"):
    M,S=fof(run); mid,p,e,c=phi(M,edges); ok=c>0
    ax[0,0].errorbar(mid[ok],p[ok],yerr=e[ok],fmt='o' if run=="N512" else 's',ms=3.5,c=col[run],mfc=col[run] if run=="N512" else 'none',label=f"{run} FoF")
    ax[0,0].axvline(20*MP[run],c=col[run],ls=':',lw=1)
    if run=="N512":
        for m,(mm,dn) in th.items(): ax[1,0].plot(mid[ok],p[ok]/np.interp(np.log10(mid[ok]),np.log10(mm),dn),c={"Watson_FoF":"k","Jenkins":"C2","Angulo":"C3"}[m],label=f"N512 / hmf {m}")
    else:
        ax[1,0].plot(mid[ok],p[ok]/np.interp(np.log10(mid[ok]),np.log10(th["Watson_FoF"][0]),th["Watson_FoF"][1]),'s',c=col[run],mfc='none',ms=4,label="N128 / hmf Watson_FoF")
for m,(mm,dn) in th.items(): ax[0,0].plot(mm,dn,c={"Watson_FoF":"k","Jenkins":"C2","Angulo":"C3"}[m],lw=1,label=f"hmf {m}")
ax[0,0].set_title("FoF (b=0.2) mass function"); ax[1,0].axhline(1,c='gray',ls='--'); ax[1,0].set_ylim(0.5,1.5); ax[1,0].set_ylabel("measured / hmf"); ax[1,0].legend(fontsize=7)
# (b) HBT mass functions: host total and central-only, N128 vs N512; FoF N512 as reference
res={}
for run in ("N512","N128"):
    d=load(run); cen=d["rank"]==0
    for lab,M,ls in (("host total (central+satellites)",d["Mhost"][cen],'-'),("central only (Mbound)",d["Mb"][cen],'--')):
        mid,p,e,c=phi(M,edges); res[(run,lab)]=(mid,p,c); ok=c>0
        ax[0,1].plot(mid[ok],p[ok],ls,c=col[run],label=f"{run} HBT {lab}")
M,S=fof("N512"); mid,p,e,c=phi(M,edges); ax[0,1].plot(mid[c>0],p[c>0],':',c='k',lw=1,label="N512 FoF")
ax[0,1].set_title("HBT-HERONS bound-mass functions (centrals = one per FoF host)")
# (d) N128/N512 ratios of the HBT functions with Poisson bands
for lab,ls in (("host total (central+satellites)",'-'),("central only (Mbound)",'--')):
    m1,p1,c1=res[("N128",lab)]; m5,p5,c5=res[("N512",lab)]; ok=(c1>=3)&(c5>0)
    r=p1[ok]/p5[ok]; err=r*np.sqrt(1/c1[ok]+1/c5[ok]); ax[1,1].errorbar(m1[ok],r,yerr=err,fmt='o' if ls=='-' else 's',ms=3.5,capsize=2,label=lab)
ax[1,1].axhline(1,c='gray',ls='--'); ax[1,1].set_ylim(0.3,2.5); ax[1,1].set_yscale('log'); ax[1,1].set_ylabel("N128 / N512"); ax[1,1].legend(fontsize=8); ax[1,1].set_title("Convergence of the HBT mass functions")
for a in ax.flat: a.set_xscale('log'); a.set_xlim(1e9,1.5e13)
for a in ax[0]: a.set_yscale('log'); a.set_ylim(3e-5,8); a.set_ylabel(r"dn/dlog$_{10}$M  [(Mpc/h)$^{-3}$ dex$^{-1}$]"); a.legend(fontsize=7)
for a in ax[1]: a.set_xlabel(r"mass [M$_\odot$/h]")
fig.suptitle("z=4: mass functions in the 50 Mpc/h box (dotted verticals: 20-particle limits)",y=0.995)
plt.tight_layout(); plt.savefig("fig1_mass_functions.png",dpi=130)
# numbers
for run in ("N128","N512"):
    d=load(run); cen=d["rank"]==0; print(run,"most massive host %.3g, FoF max %.3g"%(d["Mhost"][cen].max(),fof(run)[0].max()))
for lab in ("host total (central+satellites)","central only (Mbound)"):
    m1,p1,c1=res[("N128",lab)]; m5,p5,c5=res[("N512",lab)]
    for lo,hi in ((3e11,1e12),(1e12,5e12)):
        s=(m1>lo)&(m1<hi); print(lab,"%.0e-%.0e  N128 %d  N512 %d  ratio %.2f"%(lo,hi,c1[s].sum(),c5[s].sum(),c1[s].sum()/c5[s].sum()))

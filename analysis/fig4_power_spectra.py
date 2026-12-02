import os
import numpy as np, camb
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
B=os.environ.get("HISURFS_DATA","."); h=0.6751; Om=0.3121; Ob=0.0491; ns=0.9653; s8=0.8150; L=74.0631018
pars=camb.CAMBparams(); pars.set_cosmology(H0=100*h,ombh2=Ob*h*h,omch2=(Om-Ob)*h*h,mnu=0,omk=0); pars.InitPower.set_params(ns=ns,As=2.1e-9)
pars.set_matter_power(redshifts=[4.0,0.0],kmax=60,nonlinear=False); res=camb.get_results(pars); norm=(s8/res.get_sigma8()[-1])**2
kh,zz,P=res.get_matter_power_spectrum(minkh=1e-2/h,maxkh=60/h,npoints=500); Plin=P[list(zz).index(4.0)]*norm/h**3; k=kh*h
pars.NonLinear=camb.model.NonLinear_both; pars.NonLinearModel.set_params(halofit_version='mead2020'); pars.InitPower.set_params(ns=ns,As=2.1e-9*norm); pars.set_matter_power(redshifts=[4.0],kmax=60,nonlinear=True)
kh2,_,Pn=camb.get_results(pars).get_matter_power_spectrum(minkh=1e-2/h,maxkh=60/h,npoints=500); Pnl=Pn[0]/h**3; k2=kh2*h
ld=lambda f:np.loadtxt(f,comments="#")
d={r:ld(f"{B}/{r}/L50_{r}_snap_0125.pk") for r in ("N128","N512")}; v={r:ld(f"{B}/{r}/L50_{r}_snap_0125.pk.vel") for r in ("N128","N512")}
kNy={"N128":np.pi*128/L,"N512":np.pi*512/L}; col={"N128":"C1","N512":"C0"}
fig,ax=plt.subplots(2,2,figsize=(12,9.5))
for r in d:
    kk,P_,nm=d[r].T; ax[0,0].loglog(kk,P_,'.-',c=col[r],ms=3,lw=0.8,label=f"{r} (cosmokit, CIC, deconvolved)")
    ax[0,1].semilogx(kk,P_/np.interp(kk,k2,Pnl),c=col[r],label=f"{r} / halofit"); ax[0,1].semilogx(kk,P_/np.interp(kk,k,Plin),c=col[r],ls='--',lw=0.8,label=f"{r} / linear")
    for a in (ax[0,0],ax[0,1]): a.axvline(kNy[r]/2,c=col[r],ls=':',lw=1)
ax[0,0].loglog(k,Plin,'k--',lw=1,label="linear (CAMB)"); ax[0,0].loglog(k2,Pnl,'k-',lw=1,label="halofit (Mead 2020)")
ax[0,0].set_xlim(0.1,22); ax[0,0].set_ylim(1e-2,1e3); ax[0,0].set_xlabel("k [1/Mpc]"); ax[0,0].set_ylabel(r"P(k)  [Mpc$^3$]"); ax[0,0].legend(fontsize=8); ax[0,0].set_title("Matter power spectrum at z=4 (dotted: half the mesh Nyquist)")
ax[0,1].axhline(1,c='gray',ls='--'); ax[0,1].set_xlim(0.1,22); ax[0,1].set_ylim(0.6,1.6); ax[0,1].set_xlabel("k [1/Mpc]"); ax[0,1].set_ylabel("measured / theory"); ax[0,1].legend(fontsize=8,ncol=2); ax[0,1].set_title("Against linear theory and halofit")
# N512/N128 on common k bins (the two files share the same k bins up to the N128 Nyquist)
n=min(len(d["N128"]),len(d["N512"])); k1=d["N128"][:n,0]; P1=d["N128"][:n,1]; P5=np.interp(k1,d["N512"][:,0],d["N512"][:,1])
ax[1,0].semilogx(k1,P1/P5,'o-',c='k',ms=3); ax[1,0].axhline(1,c='gray',ls='--'); ax[1,0].set_xlim(0.1,6); ax[1,0].set_ylim(0.8,1.2)
ax[1,0].axvline(kNy["N128"]/2,c='C1',ls=':'); ax[1,0].set_xlabel("k [1/Mpc]"); ax[1,0].set_ylabel(r"P$_{N128}$ / P$_{N512}$"); ax[1,0].set_title("N128 against N512 (same large-scale phases)"); ax[1,0].xaxis.set_minor_formatter(plt.NullFormatter())
# velocity spectra: longitudinal (curl-free) and transverse (curl) parts of the mass-weighted velocity field
for r in v:
    kk=v[r][:,0]; ax[1,1].loglog(kk,v[r][:,2],'-',c=col[r],label=f"{r} longitudinal"); ax[1,1].loglog(kk,np.abs(v[r][:,3]),'--',c=col[r],label=f"{r} transverse")
ax[1,1].set_xlim(0.1,22); ax[1,1].set_xlabel("k [1/Mpc]"); ax[1,1].set_ylabel(r"P$_v$(k)  [(km/s)$^2$ Mpc$^3$]"); ax[1,1].legend(fontsize=8); ax[1,1].set_title("Velocity power spectra")
plt.tight_layout(); plt.savefig("fig4_power_spectra.png",dpi=130)
for r in d:
    kk,P_,nm=d[r].T
    for kt in (0.3,1.0,2.7,5.0,10.0):
        if kt<=kNy[r]: i=np.argmin(abs(kk-kt)); print("%s k=%.2f  P/lin %.3f  P/halofit %.3f"%(r,kk[i],P_[i]/np.interp(kk[i],k,Plin),P_[i]/np.interp(kk[i],k2,Pnl)))
for kt in (0.3,1.0,2.0,2.7,4.0): i=np.argmin(abs(k1-kt)); print("N128/N512 at k=%.2f: %.3f"%(k1[i],P1[i]/P5[i]))

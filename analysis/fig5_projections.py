import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm
from matplotlib.patches import Circle
from common import *
RHOC=5.0217e12                                   # critical density at z=4 [Msun/Mpc^3, physical] (502.17e10 in the SWIFT header)
Omz=Om*(1+z)**3/(Om*(1+z)**3+(1-Om)); x=Omz-1; DVIR=18*np.pi**2+82*x-39*x**2      # Bryan & Norman (1998), relative to critical
print("Omega_m(z=4)=%.4f  Delta_vir=%.1f x rho_crit"%(Omz,DVIR))
def rvir(Mhost):                                 # comoving Mpc/h from M [Msun/h]
    return (3*(Mhost/h)/(4*np.pi*DVIR*RHOC))**(1/3)*(1+z)*h
def smooth(g,sig):                               # periodic Gaussian smoothing via FFT
    ky=np.fft.fftfreq(g.shape[0])[:,None]; kx=np.fft.rfftfreq(g.shape[1])[None,:]
    return np.fft.irfft2(np.fft.rfft2(g)*np.exp(-2*(np.pi*sig)**2*(kx**2+ky**2)),s=g.shape)
fig,ax=plt.subplots(1,2,figsize=(15.5,7.6),constrained_layout=True); tops={}
for a,run in zip(ax,("N128","N512")):
    g=np.load(f"{B}/hbt_compare/proj_{run}_xy_1024.npy").astype(float); s=smooth(g/g.mean(),1.2)   # Sigma / <Sigma>
    s=np.clip(s,1e-3,None)
    im=a.imshow(s.T,origin='lower',extent=[0,Lbox,0,Lbox],cmap='inferno',norm=LogNorm(vmin=0.5,vmax=8),interpolation='bilinear')
    d=load(run); c=np.where(d["rank"]==0)[0]; top=c[np.argsort(d["Mhost"][c])[::-1][:20]]; tops[run]=top
    for n,i in enumerate(top):
        px,py=d["pos"][i][:2]%Lbox; r=rvir(d["Mhost"][i])
        for dx in (-Lbox,0,Lbox):
            for dy in (-Lbox,0,Lbox):
                if -r<px+dx<Lbox+r and -r<py+dy<Lbox+r: a.add_patch(Circle((px+dx,py+dy),r,fill=False,ec='cyan',lw=0.9))
        a.text(px+r*1.2,py+r*1.2,str(n+1),color='cyan',fontsize=6.5,ha='left',va='bottom')
    a.set_xlim(0,Lbox); a.set_ylim(0,Lbox); a.set_aspect('equal'); a.set_xlabel("x [Mpc/h]"); a.set_ylabel("y [Mpc/h]")
    rv=[rvir(d["Mhost"][i]) for i in top]
    a.set_title(f"{run}: all dark matter projected along z; 20 most massive haloes\nM_host = {d['Mhost'][top[-1]]:.2g}-{d['Mhost'][top[0]]:.2g} Msun/h, r_vir = {min(rv)*1e3:.0f}-{max(rv)*1e3:.0f} kpc/h (comoving)",fontsize=10)
    print(run,"top-20 host masses (1e12):",np.round(d["Mhost"][top]/1e12,2)); print("   r_vir comoving kpc/h:",np.round(np.array(rv)*1e3).astype(int))
fig.colorbar(im,ax=ax,shrink=0.8,pad=0.01,label=r"projected density  $\Sigma/\langle\Sigma\rangle$")
fig.suptitle("z=4, 50 Mpc/h box: same initial phases at 128$^3$ and 512$^3$ (circles at r_vir, Bryan & Norman 1998)")
plt.savefig("fig5_projections.png",dpi=200)
# how many of the N128 top 20 are also in the N512 top 20?
d1,d5=load("N128"),load("N512"); P1=d1["pos"][tops["N128"]]%Lbox; P5=d5["pos"][tops["N512"]]%Lbox
dm=np.linalg.norm(((P1[:,None,:]-P5[None,:,:]+Lbox/2)%Lbox)-Lbox/2,axis=2); print("N128 top-20 with an N512 top-20 counterpart within 0.3 Mpc/h:",(dm.min(axis=1)<0.3).sum())

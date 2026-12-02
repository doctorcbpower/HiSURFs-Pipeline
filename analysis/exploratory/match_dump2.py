import h5py, numpy as np, glob, os
ROOT=os.environ.get("HISURFS_DATA", os.path.expanduser("~/mnt/SWIFT")); OUT=ROOT+"/hbt_compare"
i=120; res={}
for run in ("N128","N512"):
    cols={k:[] for k in ("Nbound","Mbound","Rank","HostHaloId","pos")}
    for f in sorted(glob.glob(f"{ROOT}/{run}/hbt/{i:03d}/SubSnap_{i:03d}.*.hdf5")):
        with h5py.File(f) as h:
            ds=h["Subhalos"]
            if ds.shape[0]==0: continue
            a=ds.fields(["Nbound","Mbound","Rank","HostHaloId","ComovingMostBoundPosition"])[:]
            unit=float(h["Units/MassInMsunh"][0]); lunit=float(h["Units/LengthInMpch"][0])
            for k in ("Nbound","Mbound","Rank","HostHaloId"): cols[k].append(a[k])
            cols["pos"].append(a["ComovingMostBoundPosition"])
    Nb=np.concatenate(cols["Nbound"]);Mb=np.concatenate(cols["Mbound"]).astype(float)*unit
    Rk=np.concatenate(cols["Rank"]);H=np.concatenate(cols["HostHaloId"]);P=np.concatenate(cols["pos"])*lunit
    good=(Nb>0)&(H>=0)
    tot=np.bincount(H[good],weights=Mb[good],minlength=H.max()+1)
    nsub=np.bincount(H[good&(Rk>0)],minlength=H.max()+1)
    c=good&(Rk==0)&(Nb>=20)
    res[run+"_pos"]=P[c]; res[run+"_mcen"]=Mb[c]; res[run+"_mhost"]=tot[H[c]]; res[run+"_nsub"]=nsub[H[c]]
    print(run,c.sum(),"median host/central mass %.3f"%np.median(res[run+"_mhost"]/res[run+"_mcen"]))
np.savez(OUT+"/match120_host.npz",**res)

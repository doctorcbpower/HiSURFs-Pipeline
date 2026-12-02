import h5py, numpy as np, glob, os
ROOT=os.environ.get("HISURFS_DATA", os.path.expanduser("~/mnt/SWIFT")); OUT=ROOT+"/hbt_compare"; i=120; res={}
names=["Nbound","Mbound","Rank","HostHaloId","ComovingMostBoundPosition","VmaxPhysical","LastMaxVmaxPhysical","RmaxComoving","BoundM200Crit"]
for run in ("N128","N512"):
    c={k:[] for k in names}
    for f in sorted(glob.glob(f"{ROOT}/{run}/hbt/{i:03d}/SubSnap_{i:03d}.*.hdf5")):
        with h5py.File(f) as h:
            ds=h["Subhalos"]
            if ds.shape[0]==0: continue
            a=ds.fields(names)[:]; mu=float(h["Units/MassInMsunh"][0]); lu=float(h["Units/LengthInMpch"][0])
            for k in names: c[k].append(a[k])
    c={k:np.concatenate(v) for k,v in c.items()}
    m=(c["Nbound"]>=20)
    res[run+"_pos"]=c["ComovingMostBoundPosition"][m]*lu; res[run+"_rank"]=c["Rank"][m]
    res[run+"_vmax"]=c["VmaxPhysical"][m]; res[run+"_vpeak"]=c["LastMaxVmaxPhysical"][m]
    res[run+"_rmax"]=c["RmaxComoving"][m]*lu; res[run+"_m200"]=c["BoundM200Crit"][m].astype(float)*mu
    res[run+"_mb"]=c["Mbound"][m].astype(float)*mu
    print(run, m.sum(), "Vmax range %.1f-%.1f"%(res[run+"_vmax"].min(),res[run+"_vmax"].max()))
np.savez(OUT+"/vmax120.npz",**res)

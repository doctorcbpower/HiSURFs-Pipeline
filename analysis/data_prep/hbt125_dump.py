# Dump HBT-HERONS subhalo properties at output 125 (z=4) for N128 and N512 into one npz.
# Keeps every subhalo with Nbound>0 and a valid host so that host-total masses are complete;
# the Nbound>=20 cut is applied later in the analysis.
import h5py, numpy as np, glob, os
ROOT=os.environ.get("HISURFS_DATA", os.path.expanduser("~/mnt/SWIFT")); OUT=ROOT+"/hbt_compare/hbt125.npz"; i=125
names=["Nbound","Mbound","Rank","HostHaloId","TrackId","ComovingMostBoundPosition","VmaxPhysical","LastMaxVmaxPhysical",
       "RmaxComoving","RHalfComoving","BoundR200CritComoving","BoundM200Crit","SpecificSelfPotentialEnergy",
       "SpecificSelfKineticEnergy","SpecificAngularMomentum"]
res={}
for run in ("N128","N512"):
    c={k:[] for k in names}
    for f in sorted(glob.glob(f"{ROOT}/{run}/hbt/{i:03d}/SubSnap_{i:03d}.*.hdf5")):
        with h5py.File(f) as h:
            ds=h["Subhalos"]
            if ds.shape[0]==0: continue
            a=ds.fields(names)[:]; mu=float(h["Units/MassInMsunh"][0]); lu=float(h["Units/LengthInMpch"][0])
            for k in names: c[k].append(a[k])
    c={k:np.concatenate(v) for k,v in c.items()}
    keep=c["Nbound"]>0
    for k in names: res[f"{run}_{k}"]=c[k][keep]
    res[f"{run}_mu"]=mu; res[f"{run}_lu"]=lu
    print(run,keep.sum(),"subhaloes; centrals",(c["Rank"][keep]==0).sum(),"host==-1:",(c["HostHaloId"][keep]<0).sum())
np.savez(OUT,**res); print("saved",os.path.getsize(OUT)/1e6,"MB")

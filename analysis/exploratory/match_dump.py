import h5py, numpy as np, glob, os
ROOT=os.environ.get("HISURFS_DATA", os.path.expanduser("~/mnt/SWIFT")); OUT=ROOT+"/hbt_compare"
i=120
res={}
for run in ("N128","N512"):
    P=[];M=[];N=[];R=[];T=[]
    for f in sorted(glob.glob(f"{ROOT}/{run}/hbt/{i:03d}/SubSnap_{i:03d}.*.hdf5")):
        with h5py.File(f) as h:
            ds=h["Subhalos"]; 
            if ds.shape[0]==0: continue
            a=ds.fields(["Nbound","Mbound","Rank","ComovingMostBoundPosition","TrackId"])[:]
            unit=float(h["Units/MassInMsunh"][0]); lunit=float(h["Units/LengthInMpch"][0])
            sel=(a["Nbound"]>=20)&(a["Rank"]==0)
            P.append(a["ComovingMostBoundPosition"][sel]*lunit); M.append(a["Mbound"][sel].astype(float)*unit)
            N.append(a["Nbound"][sel]); T.append(a["TrackId"][sel])
    res[run+"_pos"]=np.concatenate(P); res[run+"_m"]=np.concatenate(M); res[run+"_n"]=np.concatenate(N)
    print(run,len(res[run+"_m"]),lunit,unit)
np.savez(OUT+"/match120.npz",**res)

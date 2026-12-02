import h5py, numpy as np, glob, json, os, sys, time
ROOT=os.environ.get("HISURFS_DATA", os.path.expanduser("~/mnt/SWIFT"))
OUT=os.path.join(ROOT,"hbt_compare")
zlist=[float(l) for l in open(f"{ROOT}/N512/output_list.txt") if l.strip() and not l.startswith('#')]
edges=10**np.arange(9.0,13.5001,0.1)            # Msun/h
res={}
for run in ("N128","N512"):
    out={}
    for i in range(126):
        files=sorted(glob.glob(f"{ROOT}/{run}/hbt/{i:03d}/SubSnap_{i:03d}.*.hdf5"))
        if not files: continue
        Nb=[];Mb=[];Rk=[]
        unit=None
        try:
            for f in files:
                with h5py.File(f) as h:
                    ds=h["Subhalos"]
                    if ds.shape[0]==0: 
                        unit=float(h["Units/MassInMsunh"][0]); continue
                    a=ds.fields(["Nbound","Mbound","Rank"])[:]
                    Nb.append(a["Nbound"]);Mb.append(a["Mbound"]);Rk.append(a["Rank"])
                    unit=float(h["Units/MassInMsunh"][0])
        except Exception as e:
            print(run,i,"READ FAIL",e,flush=True); continue
        if Nb:
            Nb=np.concatenate(Nb);Mb=np.concatenate(Mb).astype(float)*unit;Rk=np.concatenate(Rk)
        else:
            Nb=np.array([]);Mb=np.array([]);Rk=np.array([])
        b=Nb>=20; c=b&(Rk==0)
        out[i]=dict(z=zlist[i],nfile=len(files),nentries=int(len(Nb)),nbound20=int(b.sum()),ncen20=int(c.sum()),
                    nsat20=int((b&(Rk>0)).sum()),mmax=float(Mb[b].max()) if b.any() else 0.0,
                    hist_cen=np.histogram(Mb[c],bins=edges)[0].tolist(),hist_all=np.histogram(Mb[b],bins=edges)[0].tolist())
        if i%10==0: print(run,i,out[i]["z"],out[i]["ncen20"],flush=True)
    res[run]=out
    json.dump(dict(edges=edges.tolist(),runs=res),open(f"{OUT}/hbt_summary.json","w"))
print("DONE",flush=True)

# Project all dark-matter particles along z onto an NPIX x NPIX grid (nearest-grid-point counts),
# streaming the snapshot in chunks so the 8 GB N512 snapshot never has to fit in memory (VM has ~3 GB).
import h5py, numpy as np, glob, os, sys, time
ROOT=os.environ.get("HISURFS_DATA", os.path.expanduser("~/mnt/SWIFT")); NPIX=1024; CH=4_000_000
for run in ("N128","N512"):
    t0=time.time(); grid=np.zeros(NPIX*NPIX,dtype=np.int64); n=0
    for f in sorted(glob.glob(f"{ROOT}/{run}/snap_0125/snap_0125.[0-9]*.hdf5")):
        with h5py.File(f) as h:
            L=float(h["Header"].attrs["BoxSize"][0]); X=h["PartType1/Coordinates"]
            for s in range(0,X.shape[0],CH):
                x=X[s:s+CH,:2]                      # only x,y needed for a z-projection
                ix=np.clip((x[:,0]/L*NPIX).astype(np.int64),0,NPIX-1); iy=np.clip((x[:,1]/L*NPIX).astype(np.int64),0,NPIX-1)
                grid+=np.bincount(ix*NPIX+iy,minlength=NPIX*NPIX); n+=len(x)
        print(run,os.path.basename(f),n,"%.0fs"%(time.time()-t0),flush=True)
    np.save(f"{ROOT}/hbt_compare/proj_{run}_xy_{NPIX}.npy",grid.reshape(NPIX,NPIX)); print(run,"done",n,flush=True)

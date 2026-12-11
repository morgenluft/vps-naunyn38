import pycolmap, numpy as np, cv2, json, sys, time
maxper=int(sys.argv[1]) if len(sys.argv)>1 else 99
r=pycolmap.Reconstruction('sparse3/0'); f=json.load(open('frame.json'))
s=f['scale']; up=np.array(f['up']); g=f['ground']; rc=np.array(f['ref_center'])
e1=np.cross(up,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(up,e1); o=rc-((rc@up)-g)*up
Mw=np.stack([e1,up,-e2])
def T(X): return ((np.atleast_2d(X)-o)@Mw.T)*s
D=np.load('db2_desc.npy'); X=np.load('db2_xyz.npy'); P=np.load('db2_src.npy')
if maxper<99:
    keep=[]; cnt={}
    for i,p in enumerate(P):
        if cnt.get(p,0)<maxper: keep.append(i); cnt[p]=cnt.get(p,0)+1
    D=D[keep]; X=X[keep]
print('db',len(D))
cam=list(r.cameras.values())[0]; fx,cx,cy,k=cam.params
K=np.array([[fx,0,cx],[0,fx,cy],[0,0,1.]]); dist=np.array([k,0,0,0.])
# ground truth camera centers by time (map frames w_i at 2fps)
gt={}
for im in r.images.values():
    if not im.name.startswith('w_'): continue
    cw=im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
    R=cw.rotation.matrix(); c=-R.T@cw.translation; i=int(im.name[2:6]); gt[i]=T(c)[0]
orb=cv2.ORB_create(nfeatures=1500, scaleFactor=1.2, nlevels=8)
bf=cv2.BFMatcher(cv2.NORM_HAMMING)
res=[]; t0=time.time()
for qi in range(1,123):
    img=cv2.imread(f'q/q_{qi:03d}.jpg',0); kp,de=orb.detectAndCompute(img,None)
    if de is None: res.append((qi,0,0,np.nan)); continue
    m=bf.knnMatch(de,D,k=2); good=[a for a,b in m if a.distance<0.8*b.distance]
    if len(good)<12: res.append((qi,len(good),0,np.nan)); continue
    obj=X[[g.trainIdx for g in good]].astype(np.float64); img_pts=np.array([kp[g.queryIdx].pt for g in good])
    ok,rv,tv,inl=cv2.solvePnPRansac(obj,img_pts,K,dist,iterationsCount=500,reprojectionError=4.0,flags=cv2.SOLVEPNP_EPNP)
    if not ok or inl is None or len(inl)<12: res.append((qi,len(good),0 if inl is None else len(inl),np.nan)); continue
    ok,rv,tv=cv2.solvePnP(obj[inl[:,0]],img_pts[inl[:,0]],K,dist,rv,tv,True,cv2.SOLVEPNP_ITERATIVE)
    R,_=cv2.Rodrigues(rv); c=(-R.T@tv).ravel()
    # query at t=qi-1+0.25 (1fps from 0.25) -> map frame index i with time (i-1)*0.5 ~ ; nearest two
    tq=(qi-1)+0.25; i0=int(tq/0.5)+1
    if i0 in gt and i0+1 in gt: ref=(gt[i0]+gt[i0+1])/2; err=np.linalg.norm(c-ref)
    else: err=-1
    res.append((qi,len(good),len(inl),err))
a=np.array(res,float); e=a[:,3].copy(); nogt=(e==-1); e[nogt]=np.nan
print('ortet',np.sum(a[:,2]>=12),'von',len(a),'| ohne Vergleichswert',nogt.sum())
print('nicht geortet:',[(int(x[0]),int(x[1]),int(x[2])) for x in a if x[2]<12])
print('found',np.sum(~np.isnan(e)) ,'of',len(a),'| pos err median %.2f m p90 %.2f max %.2f'%(np.nanmedian(e),np.nanpercentile(e,90),np.nanmax(e)),'| inliers median',np.median(a[:,2]),'| %.0f ms/query'%((time.time()-t0)/len(a)*1000))

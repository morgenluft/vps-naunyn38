import numpy as np, cv2, json, glob, sys, pycolmap
D=np.load(sys.argv[1]); X=np.load(sys.argv[2])
r=pycolmap.Reconstruction('sparse3/0'); cam=list(r.cameras.values())[0]; fx,cx,cy,k=cam.params
K=np.array([[fx,0,cx],[0,fx,cy],[0,0,1.]]); dist=np.array([k,0,0,0.])
orb=cv2.ORB_create(nfeatures=1500); bf=cv2.BFMatcher(cv2.NORM_HAMMING)
C=[]; n=0; fails=[]
for fn in sorted(glob.glob('qd/*.jpg')):
    n+=1; img=cv2.imread(fn,0); kp,de=orb.detectAndCompute(img,None)
    m=bf.knnMatch(de,D,k=2); good=[a for a,b in m if a.distance<0.8*b.distance]
    if len(good)<12: fails.append(fn[-7:-4]); continue
    obj=X[[g.trainIdx for g in good]].astype(np.float64); ip=np.array([kp[g.queryIdx].pt for g in good])
    ok,rv,tv,inl=cv2.solvePnPRansac(obj,ip,K,dist,iterationsCount=500,reprojectionError=4.0,flags=cv2.SOLVEPNP_EPNP)
    if not ok or inl is None or len(inl)<20: fails.append(fn[-7:-4]); continue
    R,_=cv2.Rodrigues(rv); C.append((-R.T@tv).ravel())
C=np.array(C); print('geortet',len(C),'von',n,'| Position median',np.median(C,0).round(2),'| Abstand zu (0,1.5,0): median %.2f m, p90 %.2f m'%(np.median(np.linalg.norm(C-[0,1.5,0],axis=1)),np.percentile(np.linalg.norm(C-[0,1.5,0],axis=1),90)))
print('fails',fails)

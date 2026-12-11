import pycolmap, numpy as np, cv2, json
r=pycolmap.Reconstruction('sparse3/0'); f=json.load(open('frame.json'))
s=f['scale']; up=np.array(f['up']); g=f['ground']; rc=np.array(f['ref_center'])
e1=np.cross(up,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(up,e1); o=rc-((rc@up)-g)*up
Mw=np.stack([e1,up,-e2])
def T(X): return ((np.atleast_2d(X)-o)@Mw.T)*s
cam=list(r.cameras.values())[0]; fx,cx,cy,k=cam.params
K=np.array([[fx,0,cx],[0,fx,cy],[0,0,1.]]); dist=np.array([k,0,0,0.])
pose=json.load(open('pose.json')); Rs=[np.array(R) for R in pose['Rs']]
ref=json.load(open('ref.json')); fref=ref['f']; k1ref=ref['k1']
Kr=np.array([[fref,0,360],[0,fref,640],[0,0,1.]])
# Kameras im lokalen Rahmen: R_c2l, c
W={}; A=[]; rcs=[]
for im in r.images.values():
    cw=im.cam_from_world() if callable(im.cam_from_world) else im.cam_from_world
    Rwc=cw.rotation.matrix(); c=-Rwc.T@np.array(cw.translation); Rc2l=Mw@Rwc.T; cl=T(c)[0]
    if im.name.startswith('w_'): W[int(im.name[2:6])]=(im.name,Rc2l,cl)
    else:
        kk=int(im.name[2:5]); A.append(Rc2l@Rs[kk-1].T); rcs.append(cl)
U,S_,Vt=np.linalg.svd(sum(A)); Aavg=U@Vt; mc=np.mean(rcs,0)
print('A Streuung (Grad):',np.round([np.degrees(np.arccos(np.clip((np.trace(a@Aavg.T)-1)/2,-1,1))) for a in A],2)[:10], 'Standpunkt', mc.round(2))
np.save('A_pano2local.npy',Aavg); np.save('marker_local.npy',mc)
orb=cv2.ORB_create(nfeatures=1500); bf=cv2.BFMatcher(cv2.NORM_HAMMING)
def feats(path,Kc,dc):
    img=cv2.imread(path,0); kp,de=orb.detectAndCompute(img,None); pts=np.array([q.pt for q in kp])
    return kp,de,cv2.undistortPoints(pts.reshape(-1,1,2),Kc,dc).reshape(-1,2)
WF={i:feats('img2/'+n,K,dist) for i,(n,_,_) in W.items()}
D=list(np.load('db2_desc.npy')); X=list(np.load('db2_xyz.npy')); added=0
def P(Rc2l,c): Rl2c=Rc2l.T; return np.hstack([Rl2c,(-Rl2c@c)[:,None]])
for kk in range(1,75):
    Rc2l=Aavg@Rs[kk-1]; c=mc; kp,de,u=feats(f'g/{kk:03d}.jpg',Kr,np.array([k1ref,0,0,0.]))
    fw=Rc2l@[0,0,1]
    cand=[]
    for i,(n,Rw,cw) in W.items():
        if np.degrees(np.arccos(np.clip(fw@(Rw@[0,0,1]),-1,1)))<40 and np.linalg.norm(cw-c)>1.0: cand.append(i)
    best={}
    for i in cand[::max(1,len(cand)//8)]:
        kpw,dew,uw=WF[i]; m=bf.knnMatch(de,dew,k=2); good=[a for a,b in m if a.distance<0.75*b.distance]
        if len(good)<15: continue
        a=np.array([u[q.queryIdx] for q in good]); b=np.array([uw[q.trainIdx] for q in good])
        Pa=P(Rc2l,c); Pb=P(W[i][1],W[i][2]); Xh=cv2.triangulatePoints(Pa,Pb,a.T,b.T); Xl=(Xh[:3]/Xh[3]).T
        for q,xl,pa,pb in zip(good,Xl,a,b):
            xa=Pa[:,:3]@xl+Pa[:,3]; xb=Pb[:,:3]@xl+Pb[:,3]
            if xa[2]<=0 or xb[2]<=0: continue
            if np.linalg.norm(xa[:2]/xa[2]-pa)*fref>2 or np.linalg.norm(xb[:2]/xb[2]-pb)*fx>2: continue
            v1=xl-c; v2=xl-W[i][2]; ang=np.degrees(np.arccos(np.clip(v1@v2/np.linalg.norm(v1)/np.linalg.norm(v2),-1,1)))
            if ang<2 or np.linalg.norm(v1)>70: continue
            if q.queryIdx not in best or ang>best[q.queryIdx][1]: best[q.queryIdx]=(xl,ang)
    for qi,(xl,ang) in best.items(): D.append(de[qi]); X.append(xl.astype(np.float32)); added+=1
D=np.array(D,np.uint8); X=np.array(X,np.float32)
np.save('db3_desc.npy',D); np.save('db3_xyz.npy',X); print('db3',len(D),'neu vom Standpunkt',added)

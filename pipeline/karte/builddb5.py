import pycolmap, numpy as np, json
from scipy.spatial import cKDTree
r=pycolmap.Reconstruction('sparse3/0'); f=json.load(open('frame.json'))
s=f['scale']; up=np.array(f['up']); g=f['ground']; rc=np.array(f['ref_center'])
e1=np.cross(up,[0,0,1.0]); e1/=np.linalg.norm(e1); e2=np.cross(up,e1); o=rc-((rc@up)-g)*up
Mw=np.stack([e1,up,-e2])
def T(X): return ((np.atleast_2d(X)-o)@Mw.T)*s
A=np.load('A_pano2local.npy'); mc=np.load('marker_local.npy')
P=np.array([T(p.xyz)[0] for p in r.points3D.values() if p.error<2 and p.track.length()>=3])
P=np.vstack([P,np.load('db2_xyz.npy')])
v=P-mc; dist=np.linalg.norm(v,axis=1); u=v/dist[:,None]
tree=cKDTree(u)
n=37000; rd=np.fromfile('ref_desc.bin',np.uint8).reshape(-1,32); rr=np.fromfile('ref_rays.bin',np.float32).reshape(-1,3)
rl=(A@rr.T).T
th=np.radians(0.8)
keep=[];X=[];ng=0
for i,ray in enumerate(rl):
    idx=tree.query_ball_point(ray, 2*np.sin(th/2))
    dg=mc[1]/(-ray[1]) if ray[1]<-0.05 else np.inf     # Schnitt mit dem Boden
    dm=None
    if len(idx)>=2:
        d=np.sort(dist[idx]); grp=d[d<=d[0]*1.12]
        if len(grp)>=2: dm=np.median(grp)
    if dm is not None and dm<dg*0.92: keep.append(i); X.append(mc+ray*dm)
    elif dg<25: keep.append(i); X.append(mc+ray*dg); ng+=1
    elif dm is not None: keep.append(i); X.append(mc+ray*dm)
print('davon Boden',ng)
X=np.array(X,np.float32); D4=rd[keep]
print('Panorama-Merkmale mit Tiefe',len(keep),'von',len(rd), '| Entfernung median %.1f m'%np.median(np.linalg.norm(X-mc,axis=1)))
D=np.vstack([np.load('db2_desc.npy'),D4]); XX=np.vstack([np.load('db2_xyz.npy'),X])
np.save('db5_desc.npy',D); np.save('db5_xyz.npy',XX); print('db5',len(D))

"""Lists loose pieces that touch nothing which stands on the ground.   blender -b minoru-park.blend -P test_floating.py"""
import bpy,sys,numpy as np,collections
from mathutils import Vector
from mathutils.bvhtree import BVHTree
GR={'grass','path','concrete','pavers','asphalt','turf','blue','clay','court','rubber','sand','bed','courtgreen','kerb','floortile','gymfloor','floorwood','pooltile'}; SKIP={'water','poolwater','line','lineyellow','lineblue','falls'}
V=[];F=[];M=[];b=0
for o in bpy.data.objects:
    if o.type!='MESH' or o.name[:2] not in('s_','d_'): continue
    me=o.data;n=[m.name for m in me.materials];v=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',v);V.append(v.reshape(-1,3))
    for p in me.polygons: F.append([b+i for i in p.vertices]);M.append(n[p.material_index])
    b+=len(me.vertices)
V=np.concatenate(V).astype(float)
_,inv=np.unique(np.round(V/.003).astype(np.int64),axis=0,return_inverse=True);inv=inv.ravel()
par=list(range(inv.max()+1+1)); G0=len(par)-1
def f(a):
    while par[a]!=a: par[a]=par[par[a]];a=par[a]
    return a
def u(a,b): a,b=f(a),f(b); par[a]=b if a!=b else par[a]
FF=[];MM=[]
for q,m in zip(F,M):
    if m in SKIP: continue
    FF.append(q);MM.append(m);a=int(inv[q[0]])
    for k in q[1:]: u(a,int(inv[k]))
    if m in GR: u(a,G0)
T=BVHTree.FromPolygons([tuple(p) for p in V],FF)
root=[f(int(inv[q[0]])) for q in FF]
# join pieces that touch: probe points on every face of every piece that is not ground
g=f(G0); 
for i,q in enumerate(FF):
    if MM[i] in GR: continue
    P=V[q]; c=P.mean(0); pts=[c]+list(P)+list((P+np.roll(P,-1,0))/2)
    for p in pts:
        for co,no,j,d in T.find_nearest_range(Vector(p),.035):
            if root[j]!=root[i]: u(root[i],root[j])
for i,j in T.overlap(T):
    if i<j and root[i]!=root[j]: u(root[i],root[j])
g=f(G0); C=collections.defaultdict(list)
for i,q in enumerate(FF):
    r=f(root[i])
    if r!=g: C[r].append(i)
TG=BVHTree.FromPolygons([tuple(p) for p in V],[q for q,m in zip(FF,MM) if m in GR])
def up(p):
    h=TG.ray_cast(Vector((p[0],p[1],p[2]+.3)),Vector((0,0,-1)),50); return p[2]-h[0].z if h[0] is not None else 0
L=[]
for r,I in C.items():
    P=V[np.concatenate([FF[i] for i in I])]
    if abs(P[:,0].mean())>400 or abs(P[:,1].mean())>500 or min(up(p) for p in P[np.argsort(P[:,2])[:60]])<.04: continue
    lo,hi=P.min(0),P.max(0);L.append((float(np.prod(np.maximum(hi-lo,.05))),lo,hi,dict(collections.Counter(MM[i] for i in I).most_common(3))))
k=collections.defaultdict(list)
for s,lo,hi,m in sorted(L,key=lambda q:-q[0]): k[(tuple(sorted(m)),tuple(np.round(np.sort((hi-lo)[:2]),0)),round(float(hi[2]-lo[2]),1))].append((lo,hi))
for key,w in k.items(): print('FLOAT',len(w),'x',key[0],'size',np.round(w[0][1]-w[0][0],2),'at',[tuple(np.round((a+b)/2,1)) for a,b in w[:3]],'bottom',round(w[0][0][2],2))
print('RESULT floating:','PASS' if not L else f'FAIL {len(L)}')

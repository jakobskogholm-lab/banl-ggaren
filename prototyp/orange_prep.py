import numpy as np, pickle, time
from skimage.graph import MCP_Geometric
from scipy.ndimage import binary_dilation, binary_erosion
from ocad import load
import raster as R
L=pickle.load(open('layers.pkl','rb'))
D=pickle.load(open('net.pkl','rb')); G,pace=D['G'],D['pace']
WX0,WX1,WY0,WY1=D['win']; S=lambda a:a[WY0:WY1,WX0:WX1]; l={k:S(v) for k,v in L.items()}
Hh,Ww=pace.shape
# ---- catching features (uppfångare) ----
open_=l['open']|l['rough']; marsh=l['marsh']|l['marsh_x']; water=l['water']
edge=lambda m: m & ~binary_erosion(m,iterations=1)
catch=(l['path']|l['road']|l['roadbig']|l['stream']|l['fence']|l['fence_ok']|edge(open_)|edge(marsh)|edge(water)|l['cliff'])
# ---- control feature candidates ----
syms,objs=load(R.MAPF)
FEAT={205:'Stor sten',204:'Sten',115:'Speciellt terrängföremål',526:'Röse',523:'Ruin',203:'Stenbrott',
      417:'Särpräglat träd',418:'Särpräglat träd',311:'Brunn',109:'Kulle',110:'Kulle',111:'Grop',112:'Grop',303:'Vattenhål'}
feats=[]
for o in objs:
    k=o['sym']//1000
    if o['sym']%1000==0 and k in FEAT and o['pts']:
        px,py=R.to_px(*o['pts'][0][:2]); x,y=px-WX0,py-WY0
        if 0<=x<Ww and 0<=y<Hh: feats.append((k,int(y),int(x)))
# isolation: no same-type feature within 50 m (sportslig rättvisa / tydlighet)
arr=np.array([(f[1],f[2]) for f in feats]); types=np.array([f[0] for f in feats])
cands=[]
for i,(k,y,x) in enumerate(feats):
    same=np.isin(types,[k] if k not in (109,110) else [109,110]) if True else None
    d=np.hypot(*(arr[same]-(y,x)).T)*2.5
    if (d<50).sum()>1: continue          # inte isolerat
    if k==204: continue                  # små stenar för otydliga på orange
    if not np.isfinite(pace[y,x]) or pace[y,x]>1.5: continue   # ej i grönt/sankt/förbjudet
    cands.append(dict(y=y,x=x,desc=FEAT[k],onpath=False))
for n in G.nodes:
    if G.degree(n)>=3:
        y,x=map(int,G.nodes[n]['o'])
        if binary_dilation(l['roadbig'][max(y-3,0):y+4,max(x-3,0):x+4]).any(): continue
        cands.append(dict(y=y,x=x,desc='Stigkorsning',onpath=True))
# thin out candidates closer than 25 m
keep=[]
for c in cands:
    if all(np.hypot(c['y']-k['y'],c['x']-k['x'])*2.5>=25 for k in keep): keep.append(c)
cands=keep
print('kandidater',len(cands),{d:sum(c['desc']==d for c in cands) for d in set(c['desc'] for c in cands)})
# ---- travel cost matrix (seconds-ish: pace*metres) ----
t=time.time(); N=len(cands); C=np.full((N,N),np.inf,np.float32)
ends=[(c['y'],c['x']) for c in cands]
for i,c in enumerate(cands):
    m=MCP_Geometric(pace); costs,_=m.find_costs([(c['y'],c['x'])],max_cumulative_cost=500)
    C[i]=[costs[e]*2.5 for e in ends]
print('matrix',time.time()-t)
pickle.dump(dict(cands=cands,C=C,catch=catch),open('orange_prep.pkl','wb'))

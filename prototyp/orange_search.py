import numpy as np, pickle, random, math, sys
from skimage.graph import MCP_Geometric
P_=pickle.load(open('orange_prep.pkl','rb')); cands,C,catch=P_['cands'],P_['C'],P_['catch']
D=pickle.load(open('net.pkl','rb')); G,pace=D['G'],D['pace']
B=pickle.load(open('best.pkl','rb'))['seq']
RULES=dict(name='Orange',length=(2700,3300),target=3000,legs=(150,600),controls=(9,11),
           min_sep=60,min_turn=35,catch_range=120,catch_width_frac=0.7,attack_range=200)
def snap(y,x):   # snap user-chosen point to nearest passable cell
    ys,xs=np.where(np.isfinite(pace[max(y-20,0):y+21,max(x-20,0):x+21]))
    k=np.argmin((ys+max(y-20,0)-y)**2+(xs+max(x-20,0)-x)**2); return ys[k]+max(y-20,0),xs[k]+max(x-20,0)
def make_course(start,finish,seed=0,iters=30000):
    start=snap(*start); finish=snap(*finish)
    pts=[(c['y'],c['x']) for c in cands]+[start,finish]
    N=len(cands); S_,F_=N,N+1
    CC=np.full((N+2,N+2),np.inf,np.float32); CC[:N,:N]=C
    for idx,p in ((S_,start),(F_,finish)):
        m=MCP_Geometric(pace); cost,_=m.find_costs([p])
        row=np.array([cost[q]*2.5 for q in pts]); CC[idx]=row; CC[:,idx]=row
    xy=np.array(pts,float)*2.5
    eu=lambda a,b: float(np.hypot(*(xy[a]-xy[b])))
    def catching(a,b):           # tydlig uppfångare bakom kontroll b, sett från a
        if b>=N or cands[b]['onpath']: return True
        u=(xy[b]-xy[a])/max(eu(a,b),1); hits=0; rays=np.radians(np.linspace(-35,35,7))
        for r in rays:
            v=np.array([u[0]*math.cos(r)-u[1]*math.sin(r),u[0]*math.sin(r)+u[1]*math.cos(r)])
            for d in range(10,RULES['catch_range'],5):
                y,x=((xy[b]+v*d)/2.5).astype(int)
                if 0<=y<catch.shape[0] and 0<=x<catch.shape[1] and catch[y,x]: hits+=1;break
        return hits/len(rays)>=RULES['catch_width_frac']
    def attack(a,b):             # inläsningspunkt inom 200 m före kontrollen
        if b>=N or cands[b]['onpath']: return True
        u=(xy[a]-xy[b])/max(eu(a,b),1)
        for d in range(30,RULES['attack_range'],5):
            for off in (-30,-15,0,15,30):
                p=xy[b]+u*d+np.array([-u[1],u[0]])*off; y,x=(p/2.5).astype(int)
                if 0<=y<catch.shape[0] and 0<=x<catch.shape[1] and catch[y,x]: return True
        return False
    ok_cache={}
    def leg_ok(a,b):
        k=(a,b)
        if k not in ok_cache:
            e=eu(a,b)
            ok_cache[k]=(RULES['legs'][0]<=e<=RULES['legs'][1] and np.isfinite(CC[a,b]) and CC[a,b]<1.9*e*0.8+200
                          and catching(a,b) and attack(a,b))
        return ok_cache[k]
    def ang(a,b,c):
        v1=xy[a]-xy[b]; v2=xy[c]-xy[b]
        return math.degrees(math.acos(np.clip(v1@v2/np.linalg.norm(v1)/np.linalg.norm(v2),-1,1)))
    def cross(p1,p2,p3,p4):
        d=lambda a,b,c:(c[0]-a[0])*(b[1]-a[1])-(c[1]-a[1])*(b[0]-a[0])
        return d(p1,p2,p3)*d(p1,p2,p4)<0 and d(p3,p4,p1)*d(p3,p4,p2)<0
    def score(seq):
        legs=[eu(a,b) for a,b in zip(seq,seq[1:])]; tot=sum(legs)
        s=-abs(tot-RULES['target'])/60
        s+=np.std(legs[:-1])/60                         # variation i sträcklängd
        s+=sum(1 for n in seq[1:-1] if not cands[n]['onpath'])*0.6   # mer kurvbild/terräng
        s+=0.4*len({cands[n]['desc'] for n in seq[1:-1]})
        s-=2*sum(cross(xy[a],xy[b],xy[c],xy[d]) for i,(a,b) in enumerate(zip(seq,seq[1:])) for c,d in list(zip(seq,seq[1:]))[i+2:])
        return s,tot
    random.seed(seed); best=None
    near=[n for n in range(N)]
    for it in range(iters):
        ncon=random.randint(*RULES['controls']); seq=[S_]; ok=True
        for k in range(ncon):
            last=seq[-1]; remaining=ncon-k
            opts=[n for n in near if n not in seq and leg_ok(last,n)
                  and all(eu(n,m)>=RULES['min_sep'] for m in seq[1:])
                  and (len(seq)<2 or ang(seq[-2],last,n)>=RULES['min_turn'])
                  and eu(n,F_)<=RULES['legs'][1]*remaining]
            if not opts: ok=False;break
            seq.append(random.choice(opts))
        if not ok: continue
        if not (100<=eu(seq[-1],F_)<=400): continue
        seq.append(F_); sc=score(seq)
        if best is None or sc[0]>best[0][0]: best=(sc,seq)
    return best,xy,pts,N
if __name__=='__main__':
    ys,xs=G.nodes[B[0]]['o']; yf,xf=G.nodes[B[-1]]['o']
    best,xy,pts,N=make_course((int(ys),int(xs)),(int(yf),int(xf)))
    print(best[0],len(best[1])-2,'kontroller')
    seq=best[1]
    for i,(a,b) in enumerate(zip(seq,seq[1:])):
        print(i+1, cands[b]['desc'] if b<N else 'Mål', round(float(np.hypot(*(xy[a]-xy[b])))))
    pickle.dump(dict(seq=seq,xy=xy,pts=pts,N=N,rules=RULES),open('orange_best.pkl','wb'))

import numpy as np, pickle, random, math, networkx as nx
D=pickle.load(open('net.pkl','rb')); G,cand,pos=D['G'],D['cand'],D['pos']
from course import kind
RULES=dict(name='Vit', length=(1800,2200), legs=(110,380), controls=(8,10),
           max_decisions=3, min_sep=60, max_detour=1.8, min_turn=40)
# shortest handrail routes
dist={};path={}
for s in cand:
    d,p=nx.single_source_dijkstra(G,s,weight='len'); dist[s]=d; path[s]=p
def P(n): return pos[n]
def eu(a,b): return float(np.linalg.norm(P(a)-P(b)))
def decisions(a,b):   # junctions passed between controls = valsituationer
    return sum(1 for n in path[a][b][1:-1] if G.degree(n)>=3)
def edges_of(a,b):
    p=path[a][b]; return {frozenset(e) for e in zip(p,p[1:])}
def angle(a,b,c):
    v1=P(a)-P(b); v2=P(c)-P(b)
    return math.degrees(math.acos(np.clip(v1@v2/np.linalg.norm(v1)/np.linalg.norm(v2),-1,1)))
def leg_ok(a,b,R=RULES):
    if b not in dist[a]: return False
    e=eu(a,b)
    return R['legs'][0]<=e<=R['legs'][1] and dist[a][b]<=R['max_detour']*e and decisions(a,b)<=R['max_decisions']
center=np.mean([P(n) for n in cand],axis=0)
starts=[n for n in cand if kind(n)=='Väg-/stigkorsning' and np.linalg.norm(P(n)-center)<900]
def score(seq,R=RULES):
    tot=sum(eu(a,b) for a,b in zip(seq,seq[1:]))
    s=-abs(tot-2000)/50
    used=[edges_of(a,b) for a,b in zip(seq,seq[1:])]
    ov=sum(len(used[i]&used[j]) for i in range(len(used)) for j in range(i+1,len(used)))
    s-=3*ov
    s-=sum(abs(eu(a,b)-250)/100 for a,b in zip(seq,seq[1:]))*0.5
    s+=0.5*len({kind(n) for n in seq})
    return s,tot,ov
best=None; random.seed(1)
for it in range(40000):
    st=random.choice(starts); seq=[st]
    ncon=random.randint(*RULES['controls'])
    ok=True
    for k in range(ncon+1):
        last=seq[-1]
        opts=[n for n in cand if n not in seq and leg_ok(last,n)
              and all(eu(n,m)>=RULES['min_sep'] for m in seq)
              and (len(seq)<2 or angle(seq[-2],last,n)>=RULES['min_turn'])]
        if k==ncon:   # finish leg: back near start
            opts=[n for n in opts if eu(n,st)<=200]
        elif k>=ncon-2:
            opts=[n for n in opts if eu(n,st)<=RULES['legs'][1]*(ncon-k)]
        if not opts: ok=False;break
        seq.append(random.choice(opts))
    if not ok: continue
    sc=score(seq)
    if best is None or sc[0]>best[0][0]: best=(sc,seq)
print(best[0], len(best[1]))
seq=best[1]
pickle.dump(dict(seq=seq,rules=RULES),open('best.pkl','wb'))
for i,(a,b) in enumerate(zip(seq,seq[1:])):
    print(i+1, kind(b), round(eu(a,b)), round(dist[a][b]), decisions(a,b))

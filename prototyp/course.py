import numpy as np, pickle, random, math, networkx as nx, sknw, json, sys
from skimage.morphology import skeletonize
from skimage.graph import MCP_Geometric
from scipy.ndimage import binary_dilation
L=pickle.load(open('layers.pkl','rb'))
RES=2.5
# --- window (pixels, 2.5 m) ---
WX0,WX1,WY0,WY1=1000,2200,1400,2400
S=lambda a:a[WY0:WY1,WX0:WX1]
l={k:S(v) for k,v in L.items()}
# --- runnability: relative pace (1 = ordinary open forest), inf = impassable ---
pace=np.ones(l['open'].shape)
pace[l['rough']]=0.85; pace[l['open']]=0.75; pace[l['rockopen']]=0.85
pace[l['marsh']]=1.4; pace[l['g1']]=1.6; pace[l['g2']]=2.6; pace[l['g3']]=6
blocked=l['water']|l['marsh_x']|l['build']|l['forbid']|l['cliff']|l['fence']
pace[blocked]=np.inf
trail=l['path']|l['road']|l['pathfaint']|l['roadbig']
pace[l['pathfaint']]=0.8; pace[l['path']|l['road']]=0.6; pace[l['roadbig']]=0.65
pace[l['bridge']]=0.6
# --- handrail network (vit: stigar & vägar) ---
hand=(l['path']|l['road']|l['roadbig'])
sk=skeletonize(hand)
G=sknw.build_sknw(sk)
for u,v,d in G.edges(data=True): d['len']=d['weight']*RES
near_road=binary_dilation(l['road']|l['roadbig'],iterations=3)
near_big=binary_dilation(l['roadbig'],iterations=3)
def kind(n):
    y,x=map(int,G.nodes[n]['o']); deg=G.degree(n)
    if deg==1: return 'Stigslut'
    if near_big[y,x]: return 'BIGROAD'
    return 'Väg-/stigkorsning' if near_road[y,x] else ('Stigkorsning' if deg>=4 else 'Stigförgrening')
cand=[n for n in G.nodes if G.degree(n)>=3 and kind(n)!='BIGROAD']
pos={n:np.array(G.nodes[n]['o'][::-1])*RES for n in G.nodes}   # (x,y) metres in window
print('nodes',G.number_of_nodes(),'junction candidates',len(cand))
pickle.dump(dict(G=G,cand=cand,pace=pace,pos=pos,win=(WX0,WX1,WY0,WY1)),open('net.pkl','wb'))

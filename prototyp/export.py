import pickle, json, numpy as np
import raster as R
from course import kind
D=pickle.load(open('net.pkl','rb')); G=D['G']; WX0,WX1,WY0,WY1=D['win']
seq=pickle.load(open('best.pkl','rb'))['seq']
def mm(n):
    y,x=G.nodes[n]['o']
    return round((R.X0+(WX0+x)*R.U)/100,2), round((R.Y1-(WY0+y)*R.U)/100,2)
ctl=[]; 
for i,n in enumerate(seq):
    cid='S1' if i==0 else ('F1' if i==len(seq)-1 else str(30+i))
    ctl.append((cid,mm(n),kind(n)))
x=['<?xml version="1.0" encoding="UTF-8"?>','<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0" creator="Claude prototyp">',
 '<Event><Name>Prototyp vit bana Tumba-Tullinge</Name></Event>','<RaceCourseData>','<Map><Scale>15000</Scale></Map>']
for cid,(mx,my),k in ctl:
    t='Start' if cid=='S1' else ('Finish' if cid=='F1' else 'Control')
    x.append(f'<Control type="{t}"><Id>{cid}</Id><MapPosition x="{mx}" y="{my}" unit="mm"/></Control>')
pts=np.array([c[1] for c in ctl])*15
length=int(sum(np.linalg.norm(a-b) for a,b in zip(pts,pts[1:])))
x.append(f'<Course><Name>Vit</Name><Length>{length}</Length><Climb>0</Climb>')
for i,(cid,_,_) in enumerate(ctl):
    t='Start' if cid=='S1' else ('Finish' if cid=='F1' else 'Control')
    x.append(f'<CourseControl type="{t}"><Control>{cid}</Control>'+(f'<MapText>{i}</MapText>' if t=='Control' else '')+'</CourseControl>')
x+=['</Course>','</RaceCourseData>','</CourseData>']
open('Vit_bana_Tumba-Tullinge_IOF3.xml','w').write('\n'.join(x))
print(length); [print(c) for c in ctl]

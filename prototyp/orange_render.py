import numpy as np, pickle, math, json
from PIL import ImageDraw
from skimage.graph import MCP_Geometric
from scipy.ndimage import binary_dilation
import maprender as M, raster as R
O=pickle.load(open('orange_best.pkl','rb')); seq,xy,pts,N=O['seq'],O['xy'],O['pts'],O['N']
cands=pickle.load(open('orange_prep.pkl','rb'))['cands']; pace=pickle.load(open('net.pkl','rb'))['pace']
WX0,WY0=M.WX0,M.WY0
course=[(xy[n][1],xy[n][0]) for n in seq]          # (x,y) metres
img,geo=M.render_base(course)
M.overprint(img,geo,course).convert('RGB').save('Orange bana Tumba-Tullinge.png')
# ---- route analysis: best route + alternative route choice ----
def route(p,q,pc):
    m=MCP_Geometric(pc); m.find_costs([p],[q]); tr=np.array(m.traceback(q)); return tr
def cost(tr): return float(sum(pace[y,x] for y,x in tr)*2.5)
an=M.overprint(img,geo,course); ad=ImageDraw.Draw(an)
mx0,my0,PX,_,_=geo; toimg=lambda tr:[((x*2.5-mx0)/PX,(y*2.5-my0)/PX) for y,x in tr]
report=[]
for i,(a,b) in enumerate(zip(seq,seq[1:])):
    p,q=tuple(pts[a]),tuple(pts[b]); r1=route(p,q,pace); c1=cost(r1)
    band=np.zeros(pace.shape,bool); band[r1[:,0],r1[:,1]]=True; band=binary_dilation(band,iterations=16)  # 40 m korridor
    band[max(p[0]-12,0):p[0]+13,max(p[1]-12,0):p[1]+13]=False; band[max(q[0]-12,0):q[0]+13,max(q[1]-12,0):q[1]+13]=False
    pc=pace.copy(); pc[band]*=5; r2=route(p,q,pc); c2=cost(r2)
    choice=c2<=1.15*c1
    ad.line(toimg(r1),fill=(0,110,255,255),width=5)
    if choice: ad.line(toimg(r2),fill=(255,60,0,255),width=4)
    straight=float(np.hypot(*(xy[a]-xy[b])))
    report.append(dict(leg=i+1,till=cands[b]['desc'] if b<N else 'Mål',fagelvag_m=round(straight),
        basta_vag_m=round(float(np.hypot(*np.diff(r1,axis=0).T).sum()*2.5)), vagval='ja (alt. +%d%%)'%round((c2/c1-1)*100) if choice else 'nej'))
an.convert('RGB').save('Orange bana analys vagval.png')
json.dump(report,open('orange_report.json','w'),ensure_ascii=False,indent=1)
for r in report: print(r)
# ---- IOF XML ----
def mm(p): y,x=p; return round((R.X0+(WX0+x)*R.U)/100,2), round((R.Y1-(WY0+y)*R.U)/100,2)
X=['<?xml version="1.0" encoding="UTF-8"?>','<CourseData xmlns="http://www.orienteering.org/datastandard/3.0" iofVersion="3.0" creator="Claude prototyp">',
 '<Event><Name>Prototyp orange bana Tumba-Tullinge</Name></Event>','<RaceCourseData>','<Map><Scale>15000</Scale></Map>']
ids=[]
for i,n in enumerate(seq):
    cid='S1' if i==0 else ('F1' if i==len(seq)-1 else str(40+i)); ids.append(cid)
    t='Start' if cid=='S1' else ('Finish' if cid=='F1' else 'Control'); x,y=mm(pts[n])
    X.append(f'<Control type="{t}"><Id>{cid}</Id><MapPosition x="{x}" y="{y}" unit="mm"/></Control>')
X.append(f'<Course><Name>Orange</Name><Length>{int(sum(r["fagelvag_m"] for r in report))}</Length><Climb>0</Climb>')
for i,cid in enumerate(ids):
    t='Start' if cid=='S1' else ('Finish' if cid=='F1' else 'Control')
    X.append(f'<CourseControl type="{t}"><Control>{cid}</Control></CourseControl>')
X+=['</Course>','</RaceCourseData>','</CourseData>']
open('Orange_bana_Tumba-Tullinge_IOF3.xml','w').write('\n'.join(X))

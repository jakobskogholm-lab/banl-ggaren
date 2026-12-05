import numpy as np, pickle, math, json, networkx as nx
from PIL import Image, ImageDraw, ImageFont
from skimage.graph import MCP_Geometric
from ocad import load
import raster as R

syms,objs=load(R.MAPF)
D=pickle.load(open('net.pkl','rb')); G,pos,pace=D['G'],D['pos'],D['pace']
WX0,WX1,WY0,WY1=D['win']
B=pickle.load(open('best.pkl','rb')); seq=B['seq']
# ---------- shortcut check: optimal free route vs handrail route ----------
def cell(n): y,x=map(int,G.nodes[n]['o']); return (y,x)
mcp=None; report=[]
free_paths=[]
for i,(a,b) in enumerate(zip(seq,seq[1:])):
    m=MCP_Geometric(pace); c,_=m.find_costs([cell(a)],[cell(b)])
    free=c[cell(b)]*2.5; tr=m.traceback(cell(b)); free_paths.append(tr)
    p=nx.shortest_path(G,a,b,weight='len')
    hand=sum(pace[int(y),int(x)] for u,v in zip(p,p[1:]) for y,x in G[u][v]['pts'])*2.5
    report.append(dict(leg=i+1,straight=round(float(np.linalg.norm(pos[a]-pos[b]))),
        handrail_m=round(nx.path_weight(G,p,'len')), decisions=sum(1 for n in p[1:-1] if G.degree(n)>=3),
        time_ratio=round(float(free/hand),2)))
# ---------- render window crop ----------
pts=np.array([pos[n] for n in seq]); pad=180
mx0,my0=pts.min(0)-pad; mx1,my1=pts.max(0)+pad      # metres in window
PX=0.6   # m per output px
Wd=int((mx1-mx0)/PX); Hd=int((my1-my0)/PX)
U=R.U  # paper units per 2.5 m
def paper_to_img(x,y):
    wx=((x-R.X0)/U-WX0)*2.5; wy=((R.Y1-y)/U-WY0)*2.5
    return ((wx-mx0)/PX,(wy-my0)/PX)
img=Image.new('RGB',(Wd,Hd),'white'); dr=ImageDraw.Draw(img)
def rings(o):
    out=[[]]; p=o['pts']; i=0
    while i<len(p):
        x,y,fx,fy=p[i]
        if fy&2 and out[-1]: out.append([])
        if fx&1 and i+2<len(p) and out[-1]:
            a=out[-1][-1]; b=paper_to_img(*p[i][:2]); c2=paper_to_img(*p[i+1][:2]); d=paper_to_img(*p[i+2][:2])
            for t in np.linspace(0.1,1,10):
                u=1-t
                out[-1].append((u**3*a[0]+3*u*u*t*b[0]+3*u*t*t*c2[0]+t**3*d[0], u**3*a[1]+3*u*u*t*b[1]+3*u*t*t*c2[1]+t**3*d[1]))
            i+=3; continue
        out[-1].append(paper_to_img(x,y)); i+=1
    return [r for r in out if len(r)>=2]
def inview(o):
    return any(-50<px<Wd+50 and -50<py<Hd+50 for px,py in (paper_to_img(x,y) for x,y,_,_ in o['pts'][::5]+o['pts'][-1:]))
vis=[o for o in objs if o['pts'] and inview(o)]
def area(codes,col):
    for o in vis:
        if o['sym'] in codes and o['otp']==3:
            rs=[r for r in rings(o) if len(r)>=3]
            if not rs: continue
            m=Image.new('L',(Wd,Hd),0)
            for r in rs:
                t=Image.new('L',(Wd,Hd),0); ImageDraw.Draw(t).polygon(r,fill=255)
                m=Image.fromarray(np.array(m)^np.array(t))
            img.paste(col,mask=m)
def line(codes,col,w,dash=None):
    for o in vis:
        if o['sym'] in codes and o['otp'] in (2,3):
            for r in rings(o):
                if dash:
                    acc=0
                    for (x0,y0),(x1,y1) in zip(r,r[1:]):
                        seg=math.hypot(x1-x0,y1-y0); 
                        if seg==0: continue
                        t=0
                        while t<seg:
                            on=((acc+t)%sum(dash))<dash[0]
                            t2=min(seg,t+2)
                            if on: dr.line([(x0+(x1-x0)*t/seg,y0+(y1-y0)*t/seg),(x0+(x1-x0)*t2/seg,y0+(y1-y0)*t2/seg)],fill=col,width=w)
                            t=t2
                        acc+=seg
                else: dr.line(r,fill=col,width=w,joint='curve')
def dots(codes,col,rad):
    for o in vis:
        if o['sym'] in codes:
            x,y=paper_to_img(*o['pts'][0][:2]); dr.ellipse([x-rad,y-rad,x+rad,y+rad],fill=col)
c=R.c
YEL=(255,186,54); LYEL=(255,221,154); G1=(197,255,185); G2=(139,255,116); G3=(61,230,23)
BLUE=(0,150,230); BROWN=(190,105,40); BLACK=(0,0,0); PURP=(170,40,170)
area(c(403,404,404.001),LYEL); area(c(401,402,402.001),YEL); area(c(412),YEL)
area(c(214,214.001,214.002,213),(215,215,215))
area(c(406,407),G1); area(c(408,409),G2); area(c(410),G3)
area(c(308,310),(190,225,255)); area(c(307,307.001),(120,180,255))
area(c(301,301.001,301.004,301.005,302,302.001),BLUE)
area(c(501,501.001),(225,200,165)); area(c(520.002,520.004,709),(200,150,200))
line(c(101),BROWN,2); line(c(102),BROWN,1); line(c(103),BROWN,1,dash=(6,3)); line(c(105),BROWN,2)
line(c(304,305),BLUE,2); line(c(306),BLUE,1,dash=(5,3)); line(c(309),BLUE,2,dash=(3,3))
line(c(415,416),BLACK,1,dash=(2,3))
area(c(521,522),(70,70,70))
line(c(201.001,201.002,201.003,202.001),BLACK,2)
line(c(502.001,502.002),BLACK,7); line(c(502.001,502.002),(225,170,110),5)
line(c(503),BLACK,4); line(c(504),BLACK,3,dash=(14,4))
line(c(505,505.001,505.003),BLACK,3,dash=(14,4)); line(c(506,506.003,508,508.009),BLACK,2,dash=(10,4)); line(c(507),BLACK,2,dash=(5,5))
line(c(510),BLACK,1); line(c(516,518,513),BLACK,2); line(c(509,509.001),BLACK,4)
dots(c(204,204.001,207),BLACK,2); dots(c(205),BLACK,4); dots(c(109,110),BROWN,2); dots(c(112,111),(140,60,20),2)
dots(c(208.001,210.001),(120,120,120),1); dots(c(418,417),(30,170,30),4); dots(c(526,531,523.001,115),BLACK,3)
# ---------- course overprint (ISOM 2017: circle 5 mm, start triangle 6 mm, line 0.35 mm) ----------
scale_m=lambda mm: mm*15/PX   # 1 mm on map at 1:15000 = 15 m
def P(n): x,y=pos[n]; return ((x-mx0)/PX,(y-my0)/PX)
r=scale_m(2.5); lw=max(3,int(scale_m(0.35)))
try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',int(scale_m(4)))
except: font=ImageFont.load_default()
over=Image.new('RGBA',(Wd,Hd),(0,0,0,0)); od=ImageDraw.Draw(over)
for i,(a,b) in enumerate(zip(seq,seq[1:])):
    (x0,y0),(x1,y1)=P(a),P(b); d=math.hypot(x1-x0,y1-y0); ux,uy=(x1-x0)/d,(y1-y0)/d
    s0=scale_m(3.5) if i==0 else r; s1=r+scale_m(2) if i==len(seq)-2 else r
    od.line([(x0+ux*s0,y0+uy*s0),(x1-ux*s1,y1-uy*s1)],fill=PURP+(255,),width=lw)
sx,sy=P(seq[0]); a1=math.atan2(P(seq[1])[1]-sy,P(seq[1])[0]-sx); ts=scale_m(6)/math.sqrt(3)
od.polygon([(sx+ts*math.cos(a1+k*2*math.pi/3),sy+ts*math.sin(a1+k*2*math.pi/3)) for k in range(3)],outline=PURP+(255,),width=lw)
for k,n in enumerate(seq[1:-1],1):
    x,y=P(n); od.ellipse([x-r,y-r,x+r,y+r],outline=PURP+(255,),width=lw)
    # number placed away from legs
    best=None
    for ang in range(0,360,20):
        nx_,ny_=x+math.cos(math.radians(ang))*r*2.1,y+math.sin(math.radians(ang))*r*2.1
        def segd(p,a,b):
            p,a,b=map(np.array,(p,a,b)); t=np.clip((p-a)@(b-a)/max((b-a)@(b-a),1e-9),0,1); return np.linalg.norm(p-(a+t*(b-a)))
        dmin=min(min(np.linalg.norm(np.array(P(m))-(nx_,ny_)) for m in seq), 0.8*min(segd((nx_,ny_),P(a_),P(b_)) for a_,b_ in zip(seq,seq[1:])))
        if best is None or dmin>best[0]: best=(dmin,nx_,ny_)
    od.text((best[1],best[2]),str(k),fill=PURP+(255,),font=font,anchor='mm')
x,y=P(seq[-1])
for rr in (scale_m(2.5),scale_m(3.5)): od.ellipse([x-rr,y-rr,x+rr,y+rr],outline=PURP+(255,),width=lw)
base=img.copy()
img=Image.alpha_composite(img.convert('RGBA'),over).convert('RGB')
img.save('vit_bana.png')
an=Image.alpha_composite(base.convert('RGBA'),over); ad=ImageDraw.Draw(an)
for a,b in zip(seq,seq[1:]):
    p=nx.shortest_path(G,a,b,weight='len')
    for u,v in zip(p,p[1:]):
        pts_=G[u][v]['pts']; pl=[((x*2.5-mx0)/PX,(y*2.5-my0)/PX) for y,x in pts_]
        if len(pl)>1: ad.line(pl,fill=(0,120,255,255),width=5)
    for n in p[1:-1]:
        if G.degree(n)>=3:
            x,y=P(n); ad.ellipse([x-7,y-7,x+7,y+7],fill=(255,0,0,255))
an.convert('RGB').save('vit_analys.png')
json.dump(report,open('report.json','w'),indent=1)
for r_ in report: print(r_)
print(img.size)

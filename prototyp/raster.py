import numpy as np
from PIL import Image, ImageDraw
from ocad import load
import os
MAPF=os.environ.get('BANLAGGAREN_KARTA','karta.ocd')
SCALE=15000; RES=2.5                     # metres per cell
U=RES/(SCALE*1e-5)                       # paper units (0.01mm) per cell
X0,X1,Y0,Y1=-66100,-15300,-47100,-1300
W=int((X1-X0)/U)+1; H=int((Y1-Y0)/U)+1
def to_px(x,y): return ((x-X0)/U, (Y1-y)/U)
def rings(o):
    out=[[]]
    for x,y,fx,fy in o['pts']:
        if fy&2 and out[-1]: out.append([])
        out[-1].append(to_px(x,y))
    return [r for r in out if len(r)>=2]
def area_mask(objs,codes):
    img=np.zeros((H,W),bool)
    for o in objs:
        if o['sym'] in codes and o['otp']==3:
            rs=rings(o)
            m=Image.new('1',(W,H),0); dr=ImageDraw.Draw(m)
            for r in rs:
                if len(r)<3: continue
                t=Image.new('1',(W,H),0); ImageDraw.Draw(t).polygon(r,fill=1)
                m=Image.fromarray(np.array(m)^np.array(t))
            img|=np.array(m)
    return img
def area_mask_fast(objs,codes):
    img=np.zeros((H,W),bool)
    for o in objs:
        if o['sym'] in codes and o['otp']==3:
            rs=[r for r in rings(o) if len(r)>=3]
            if not rs: continue
            xs=[p[0] for r in rs for p in r]; ys=[p[1] for r in rs for p in r]
            bx0,by0=max(int(min(xs))-1,0),max(int(min(ys))-1,0)
            bx1,by1=min(int(max(xs))+2,W),min(int(max(ys))+2,H)
            if bx1<=bx0 or by1<=by0: continue
            acc=np.zeros((by1-by0,bx1-bx0),bool)
            for r in rs:
                t=Image.new('1',(bx1-bx0,by1-by0),0)
                ImageDraw.Draw(t).polygon([(x-bx0,y-by0) for x,y in r],fill=1)
                acc^=np.array(t)
            img[by0:by1,bx0:bx1]|=acc
    return img
def line_mask(objs,codes,width=1):
    m=Image.new('1',(W,H),0); dr=ImageDraw.Draw(m)
    for o in objs:
        if o['sym'] in codes and o['otp'] in (2,3):
            for r in rings(o): dr.line(r,fill=1,width=width)
    return np.array(m)
def point_list(objs,codes):
    return [(o['sym'],)+to_px(*o['pts'][0][:2]) for o in objs if o['sym'] in codes and o['pts']]
def c(*a): return {int(round(x*1000)) for x in a}

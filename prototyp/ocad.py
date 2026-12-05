import struct
from collections import Counter
def load(path):
    d=open(path,'rb').read()
    syms={}
    pos=struct.unpack_from('<i',d,8)[0]
    while pos:
        nxt=struct.unpack_from('<i',d,pos)[0]
        for p in struct.unpack_from('<256i',d,pos+4):
            if p:
                num,otp=struct.unpack_from('<iB',d,p+4)
                raw=d[p+56:p+56+128]
                name=raw.decode('utf-16le',errors='ignore').split('\x00')[0]
                syms[num]=(otp,name)
        pos=nxt
    objs=[]
    pos=struct.unpack_from('<i',d,12)[0]
    while pos:
        nxt=struct.unpack_from('<i',d,pos)[0]
        for i in range(256):
            o=pos+4+i*40
            P,L,S=struct.unpack_from('<iii',d,o+16)
            ot,enc,st,vt=struct.unpack_from('<4B',d,o+28)
            if P and st==1:
                n=struct.unpack_from('<i',d,P+44)[0]
                ang=struct.unpack_from('<h',d,P+6)[0]
                c=struct.unpack_from('<%di'%(2*n),d,P+56)
                pts=[(c[2*k]>>8, c[2*k+1]>>8, c[2*k]&255, c[2*k+1]&255) for k in range(n)]
                objs.append(dict(sym=S,otp=ot,pts=pts,ang=ang))
        pos=nxt
    return syms,objs
if __name__=='__main__':
    import sys
    syms,objs=load(sys.argv[1] if len(sys.argv)>1 else 'karta.ocd')
    cnt=Counter(o['sym'] for o in objs)
    for s,n in sorted(cnt.items()):
        print(s/1000, syms.get(s,('?','?')), n)
    xs=[p[0] for o in objs for p in o['pts']]; ys=[p[1] for o in objs for p in o['pts']]
    print(min(xs),max(xs),min(ys),max(ys))

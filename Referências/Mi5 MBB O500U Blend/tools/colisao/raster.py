import numpy as np, zlib, struct
def write_png(path, img):
    h,w,_=img.shape
    raw=b''.join(b'\x00'+img[y].astype(np.uint8).tobytes() for y in range(h))
    def chunk(t,d): return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
    open(path,'wb').write(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw,6))+chunk(b'IEND',b''))
class View:
    def __init__(s, ax_u, ax_v, umin, umax, vmin, vmax, ppm=100, flipu=False):
        s.au,s.av=ax_u,ax_v; s.umin,s.vmax=umin,vmax; s.ppm=ppm; s.flipu=flipu
        s.w=int((umax-umin)*ppm)+1; s.h=int((vmax-vmin)*ppm)+1; s.umax=umax
        s.img=np.full((s.h,s.w,3),255,np.uint8); s.cnt=np.zeros((s.h,s.w),np.float32)
    def px(s, P):
        P=np.asarray(P,dtype=np.float64)
        u=P[...,s.au]; v=P[...,s.av]
        x=((s.umax-u) if s.flipu else (u-s.umin))*s.ppm; y=(s.vmax-v)*s.ppm
        return x,y
    def mesh(s, V, T, maxpts=8_000_000):
        A=V[T[:,0]]; B=V[T[:,1]]; C=V[T[:,2]]
        ax,ay=s.px(A); bx,by=s.px(B); cx,cy=s.px(C)
        area=np.abs((bx-ax)*(cy-ay)-(cx-ax)*(by-ay))/2
        k=np.clip(np.ceil(area*2).astype(np.int64),1,4000)
        idx=np.repeat(np.arange(len(T)),k)
        r1=np.sqrt(np.random.rand(len(idx))); r2=np.random.rand(len(idx))
        wa=1-r1; wb=r1*(1-r2); wc=r1*r2
        x=wa*ax[idx]+wb*bx[idx]+wc*cx[idx]; y=wa*ay[idx]+wb*by[idx]+wc*cy[idx]
        xi=np.clip(x.astype(int),0,s.w-1); yi=np.clip(y.astype(int),0,s.h-1)
        np.add.at(s.cnt,(yi,xi),1)
    def shade(s, color=(150,150,150)):
        m=s.cnt>0
        s.img[m]=np.array(color)
    def dot(s, P, color, r=3):
        x,y=s.px(P); x=int(round(float(x))); y=int(round(float(y)))
        for dy in range(-r,r+1):
            for dx in range(-r,r+1):
                if dx*dx+dy*dy<=r*r and 0<=y+dy<s.h and 0<=x+dx<s.w: s.img[y+dy,x+dx]=color
    def line(s, P, Q, color):
        x0,y0=s.px(P); x1,y1=s.px(Q); n=int(max(abs(x1-x0),abs(y1-y0)))+1
        t=np.linspace(0,1,n); xs=(x0+(x1-x0)*t).astype(int); ys=(y0+(y1-y0)*t).astype(int)
        ok=(xs>=0)&(xs<s.w)&(ys>=0)&(ys<s.h); s.img[ys[ok],xs[ok]]=color
    def grid(s, step=1.0, color=(220,220,255)):
        import math
        for i in range(-20,21):
            v=i*step
            x,_=s.px([v if s.au==0 else 0, v if s.au==1 else 0, v if s.au==2 else 0])
            if 0<=x<s.w: s.img[:,int(x)]=np.minimum(s.img[:,int(x)],color)
            _,y=s.px([v if s.av==0 else 0, v if s.av==1 else 0, v if s.av==2 else 0])
            if 0<=y<s.h: s.img[int(y),:]=np.minimum(s.img[int(y),:],color)

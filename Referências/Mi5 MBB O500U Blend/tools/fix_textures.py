"""Convert DDS files BeamNG cannot render well into power-of-two .color.png textures.

BeamNG rejects 24-bit uncompressed DDS ("only RGB formats are supported") and compressed
DDS with non power-of-two sizes, showing its NO TEXTURE placeholder. DXT files without a mip
chain load but shimmer badly. Each such file is decoded, resampled to the next power of two
and saved as <name>.color.png, which the game cooks into a mipmapped DDS on first load.
Usage: python fix_textures.py [vehicle_folder ...]   (default: mod/vehicles/mi5_o500u)
"""
import json, struct, sys, zlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent.parent

def pow2(n): return n>0 and n&(n-1)==0
def next_pow2(n): return min(1<<(n-1).bit_length(),4096)

def dds_header(data):
    assert data[:4]==b'DDS ', 'not a DDS file'
    flags,h,w,pitch,_,mips=struct.unpack_from('<6I',data,8)
    pf_flags,fourcc,bits,rm,gm,bm,am=struct.unpack_from('<I4s5I',data,80)
    return dict(w=w,h=h,pitch=pitch,flags=flags,mips=mips if flags&0x20000 else 1,
                fourcc=fourcc if pf_flags&4 else None,bits=bits,masks=(rm,gm,bm,am if pf_flags&1 else 0))

def dds_ok(hd):
    """True when the game loads the file as is, with a complete mip chain."""
    full=max(hd['w'],hd['h']).bit_length()
    return hd['fourcc'] in (b'DXT1',b'DXT3',b'DXT5') and pow2(hd['w']) and pow2(hd['h']) and hd['mips']>=full

def rgb565(c):
    r=(c>>11)&31; g=(c>>5)&63; b=c&31
    return np.stack([(r<<3)|(r>>2),(g<<2)|(g>>4),(b<<3)|(b>>2)],-1).astype(np.int32)

def decode_color(blk,dxt1):
    c0=blk[...,0].astype(np.int32)|blk[...,1].astype(np.int32)<<8
    c1=blk[...,2].astype(np.int32)|blk[...,3].astype(np.int32)<<8
    p0,p1=rgb565(c0),rgb565(c1)
    four=(c0>c1)[...,None] if dxt1 else np.ones(c0.shape+(1,),bool)
    pal=np.stack([p0,p1,np.where(four,(2*p0+p1)//3,(p0+p1)//2),np.where(four,(p0+2*p1)//3,0)],-2)
    alpha=np.full(c0.shape+(4,),255,np.int32)
    if dxt1: alpha[...,3]=np.where(four[...,0],255,0)
    idx=blk[...,4:8].astype(np.uint32)
    bits=idx[...,0]|idx[...,1]<<8|idx[...,2]<<16|idx[...,3]<<24
    sel=(bits[...,None]>>(2*np.arange(16,dtype=np.uint32)))&3
    rgb=np.take_along_axis(pal,sel[...,None].astype(np.int64).repeat(3,-1),-2)
    a=np.take_along_axis(alpha,sel.astype(np.int64),-1)
    return rgb,a

def decode_dxt5_alpha(blk):
    a0=blk[...,0].astype(np.int32); a1=blk[...,1].astype(np.int32)
    eight=(a0>a1)[...,None]; k=np.arange(1,7)
    interp8=((7-k)*a0[...,None]+k*a1[...,None])//7
    k4=np.arange(1,5); interp6=((5-k4)*a0[...,None]+k4*a1[...,None])//5
    six=np.concatenate([interp6,np.zeros_like(a0)[...,None],np.full_like(a0,255)[...,None]],-1)
    pal=np.concatenate([a0[...,None],a1[...,None],np.where(eight,interp8,six)],-1)
    bits=np.zeros(a0.shape,np.uint64)
    for i in range(6): bits|=blk[...,2+i].astype(np.uint64)<<np.uint64(8*i)
    sel=(bits[...,None]>>(np.uint64(3)*np.arange(16,dtype=np.uint64)))&np.uint64(7)
    return np.take_along_axis(pal,sel.astype(np.int64),-1)

def decode_dds(path):
    data=path.read_bytes(); hd=dds_header(data); w,h=hd['w'],hd['h']; off=128
    if hd['fourcc'] in (b'DXT1',b'DXT3',b'DXT5'):
        bw,bh=max(1,(w+3)//4),max(1,(h+3)//4); size=8 if hd['fourcc']==b'DXT1' else 16
        blk=np.frombuffer(data,np.uint8,bw*bh*size,off).reshape(bh,bw,size)
        if size==8: rgb,a=decode_color(blk,True)
        else:
            rgb,_=decode_color(blk[...,8:],False)
            if hd['fourcc']==b'DXT5': a=decode_dxt5_alpha(blk[...,:8])
            else:
                nib=blk[...,:8].astype(np.int32); a=np.stack([nib&15,nib>>4],-1).reshape(bh,bw,16)*17
        img=np.concatenate([rgb,a[...,None]],-1).reshape(bh,bw,4,4,4).transpose(0,2,1,3,4).reshape(bh*4,bw*4,4)
        return img[:h,:w].astype(np.uint8)
    if hd['fourcc'] is None and hd['bits'] in (24,32):
        step=hd['bits']//8; pitch=hd['pitch'] if hd['flags']&8 and hd['pitch'] else w*step
        raw=np.frombuffer(data,np.uint8,pitch*h,off).reshape(h,pitch)[:,:w*step].reshape(h,w,step)
        px=np.zeros((h,w),np.uint32)
        for i in range(step): px|=raw[...,i].astype(np.uint32)<<(8*i)
        chans=[]
        for m in hd['masks']:
            if not m: chans.append(np.full((h,w),255,np.uint8)); continue
            shift=(m&-m).bit_length()-1; chans.append(((px&m)>>shift).astype(np.uint8))
        return np.stack(chans,-1)
    raise ValueError(f'{path.name}: unsupported DDS format {hd}')

def lanczos_taps(n_out,n_in):
    """Source indices and Lanczos-3 weights for each output sample, edges clamped."""
    scale=n_in/n_out; support=3*max(scale,1)
    centers=(np.arange(n_out)+0.5)*scale-0.5
    j=np.floor(centers-support)[:,None]+np.arange(int(np.ceil(2*support))+2)[None]
    x=(j-centers[:,None])/max(scale,1)
    wgt=np.where(np.abs(x)<3,np.sinc(x)*np.sinc(x/3),0).astype(np.float32)
    return np.clip(j,0,n_in-1).astype(np.intp),wgt/wgt.sum(1,keepdims=True)

def resample_axis0(img,n):
    idx,wgt=lanczos_taps(n,img.shape[0]); out=np.zeros((n,)+img.shape[1:],np.float32)
    for t in range(idx.shape[1]): out+=wgt[:,t,None,None]*img[idx[:,t]]
    return out

def resize(img,w,h):
    out=img.astype(np.float32)
    if h!=out.shape[0]: out=resample_axis0(out,h)
    if w!=out.shape[1]: out=resample_axis0(out.transpose(1,0,2),w).transpose(1,0,2)
    return np.clip(np.rint(out),0,255).astype(np.uint8)

def write_png(path,img):
    if (img[...,3]==255).all(): img=img[...,:3]
    h,w,c=img.shape
    up=np.diff(img.astype(np.int16),axis=0,prepend=np.zeros((1,w,c),np.int16)).astype(np.uint8)
    rows=np.concatenate([np.full((h,1),2,np.uint8),up.reshape(h,w*c)],1)
    chunk=lambda t,d: struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d))
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6 if c==4 else 2,0,0,0))
                     +chunk(b'IDAT',zlib.compress(rows.tobytes(),6))+chunk(b'IEND',b''))

def fix_vehicle(folder):
    folder=Path(folder); matfile=folder/'main.materials.json'
    mats=json.loads(matfile.read_text(encoding='utf8')); converted={}
    for dds in sorted((folder/'textures').glob('*.dds')):
        hd=dds_header(dds.read_bytes()[:128])
        if dds_ok(hd): continue
        img=decode_dds(dds); w,h=next_pow2(hd['w']),next_pow2(hd['h'])
        if (w,h)!=(hd['w'],hd['h']): img=resize(img,w,h)
        out=dds.with_name(dds.stem+'.color.png'); write_png(out,img); dds.unlink()
        converted[dds.name]=out.name
        print(f"  {dds.name}: {hd['w']}x{hd['h']} {(hd['fourcc'] or b'RGB%d'%hd['bits']).decode()} mips={hd['mips']} -> {out.name} {w}x{h}")
    for m in mats.values():
        for stage in m.get('Stages',[]):
            for key,val in stage.items():
                if not (key.endswith('Map') and isinstance(val,str)) or val.startswith('@'): continue
                name=val.rsplit('/',1)[-1]
                # The engine resolves texture paths from the virtual root; without '/' it warns on every load.
                stage[key]='/'+val.lstrip('/').rsplit('/',1)[0]+'/'+converted.get(name,name)
    matfile.write_text(json.dumps(mats,indent=2),encoding='utf8')
    print(f'{folder}: {len(converted)} textures converted')

if __name__=='__main__':
    for f in sys.argv[1:] or [ROOT/'mod/vehicles/mi5_o500u']: fix_vehicle(f)

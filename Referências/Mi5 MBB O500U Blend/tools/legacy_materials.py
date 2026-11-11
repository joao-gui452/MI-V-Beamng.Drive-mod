"""Recover Blender 2.79 texture slots discarded by modern Blender import."""
import pathlib, struct, re, json
ROOT = pathlib.Path(__file__).resolve().parent.parent
data = (ROOT / 'Mi5O500UAtt.blend').read_bytes()
assert data[:12] == b'BLENDER-v279'
blocks = {}; seq = []; p = 12
while p + 24 <= len(data):
    code, size, addr, sdna, count = struct.unpack_from('<4siQii', data, p)
    payload = data[p+24:p+24+size]
    blocks[addr] = (sdna, payload); seq.append((code, sdna, payload))
    p += 24 + size
    if code == b'DNA1': dna = payload
    if code == b'ENDB': break
p = 8
def table():
    global p
    n, = struct.unpack_from('<I', dna, p); p += 4
    out=[]
    for _ in range(n):
        end=dna.index(b'\0',p); out.append(dna[p:end].decode()); p=end+1
    p=(p+3)&~3
    return out
names=table(); assert dna[p:p+4]==b'TYPE'; p+=4
types=table(); assert dna[p:p+4]==b'TLEN'; p+=4
lengths=struct.unpack_from('<'+'H'*len(types),dna,p); p+=2*len(types); p=(p+3)&~3
assert dna[p:p+4]==b'STRC'; p+=4
n,=struct.unpack_from('<I',dna,p); p+=4
schemas=[]; by_type={}
for _ in range(n):
    ti,nf=struct.unpack_from('<HH',dna,p); p+=4
    fields={}; offset=0
    for __ in range(nf):
        ft,fn=struct.unpack_from('<HH',dna,p); p+=4
        name=names[fn]; counts=re.findall(r'\[(\d+)\]',name); cnt=1
        for c in counts: cnt*=int(c)
        size=(8 if '*' in name else lengths[ft])*cnt
        fields[re.sub(r'\[.*|\*|\(|\)', '', name)] = (offset,size,types[ft],cnt)
        offset+=size
    assert offset==lengths[ti], (types[ti],offset,lengths[ti])
    schemas.append((types[ti],fields)); by_type[types[ti]]=fields
def field(buf, typ, key):
    off,size,_,_=by_type[typ][key]; return buf[off:off+size]
def name(buf,typ):
    return field(field(buf,typ,'id'),'ID','name').split(b'\0')[0][2:].decode('utf-8','replace')
def deref(ptr):
    addr,=struct.unpack('<Q',ptr)
    return blocks.get(addr, (None,b''))[1]
result={}
for code,sdna,buf in seq:
    if code!=b'MA\0\0': continue
    matname=name(buf,'Material'); slots=[]
    ptrs=field(buf,'Material','mtex')
    for i in range(0,len(ptrs),8):
        mt=deref(ptrs[i:i+8])
        if not mt: continue
        tex=deref(field(mt,'MTex','tex'))
        if not tex: continue
        im=deref(field(tex,'Tex','ima'))
        if not im: continue
        slots.append({'image':name(im,'Image'), 'path':field(im,'Image','name').split(b'\0')[0].decode('utf8','replace'), 'mapto':int.from_bytes(field(mt,'MTex','mapto'),'little'), 'uvname':field(mt,'MTex','uvname').split(b'\0')[0].decode('utf8','replace')})
    result[matname]={'textures':slots, 'alpha':struct.unpack('<f',field(buf,'Material','alpha'))[0]}
(ROOT/'build'/'legacy_materials.json').write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding='utf8')
print('Recovered',len(result),'legacy materials;',sum(bool(m['textures']) for m in result.values()),'with texture slots')
for k in ('Material.546','Material.547','Material.022','Material.037','Vidro.000'):
    print(k,result.get(k))

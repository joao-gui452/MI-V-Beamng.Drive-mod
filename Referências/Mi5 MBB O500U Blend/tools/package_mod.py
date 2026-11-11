from pathlib import Path
import json, zipfile, hashlib, shutil
ROOT=Path(__file__).resolve().parent.parent
MOD=ROOT/'mod'; OUT=MOD/'vehicles/mi5_o500u'; DIST=ROOT/'dist'; DIST.mkdir(exist_ok=True)
report=json.loads((ROOT/'build/validation_report.json').read_text())
assert report['ok'], 'Validation must pass before packaging'
shutil.copy2(ROOT/'LEIA-ME.md',DIST/'LEIA-ME.md')
shutil.copy2(ROOT/'build/preview.png',DIST/'Previa_Blender.png')
materials=json.loads((OUT/'main.materials.json').read_text())
used=set()
for m in materials.values():
    for s in m['Stages']:
        for key,val in s.items():
            if key.endswith('Map') and isinstance(val,str) and val.lstrip('/').startswith('vehicles/'): used.add(val.lstrip('/'))
archive=DIST/'MilleniumV_O500U_v0.1_beta.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
    for path in sorted(MOD.rglob('*')):
        if not path.is_file(): continue
        rel=path.relative_to(MOD).as_posix()
        if '/textures/' in rel and rel not in used: continue
        z.write(path,rel)
    z.write(ROOT/'LEIA-ME.md','vehicles/mi5_o500u/LEIA-ME.md')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None, 'CRC failure'
    assert 'vehicles/mi5_o500u/info.json' in z.namelist()
    assert 'vehicles/mi5_o500u/mi5_o500u.interaction.json' in z.namelist()
    assert 'vehicles/mi5_o500u/display/dashboard.html' in z.namelist()
    names=z.namelist()
digest=hashlib.sha256(archive.read_bytes()).hexdigest()
summary={'archive':archive.name,'bytes':archive.stat().st_size,'entries':len(names),'sha256':digest,'static_validation':'passed','zip_crc':'passed','in_game_validation':'not performed: game belongs to another Windows user','beamng_reference_version':'0.39.4','configurations':['urbano','lotado']}
(DIST/'VALIDACAO.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf8')
(DIST/'SHA256.txt').write_text(digest+'  '+archive.name+'\n')
print(json.dumps(summary,indent=2))

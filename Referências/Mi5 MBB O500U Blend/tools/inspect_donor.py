import zipfile, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
with zipfile.ZipFile(r'E:\SteamLibrary\steamapps\common\BeamNG.drive\content\vehicles\citybus.zip') as z:
    for n in z.namelist():
        if n.endswith(('.jbeam', '.pc', '.json', '.lua', '.html', '.js')):
            dst = root / 'build' / 'reference' / n
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(z.read(n))
    print('\n'.join(n for n in z.namelist() if n.endswith(('.dae', '.html','.js'))))

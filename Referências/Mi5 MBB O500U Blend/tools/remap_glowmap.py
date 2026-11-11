"""Rename the mi5_mat_* light materials referenced by a hand-edited JBeam after export_model.py renumbered them.

build_mod.py would regenerate the glowMap too, but it also rebuilds the JBeam, .pc files and bus.lua from the donor
and discards manual edits. This only rewrites the material names, byte for byte (line endings kept).
Usage: python remap_glowmap.py <model_manifest.json saved before the export> <file.jbeam> [file.jbeam ...]
"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
old = json.loads(Path(sys.argv[1]).read_text(encoding='utf8'))['materials']
new = json.loads((ROOT / 'build/model_manifest.json').read_text(encoding='utf8'))['materials']
key =lambda m: (m['source'], m['function'], m['texture'] and Path(m['texture']).name)
by_key = {}
for name, m in new.items(): by_key.setdefault(key(m), []).append(name)
def rename(match):
    name = match.group(1).decode(); suffix = match.group(2) or b''
    found = by_key.get(key(old[name]), [])
    if len(found) != 1: raise SystemExit(f'{name}: no unique match in the new export ({found})')
    return found[0].encode() + suffix
for path in map(Path, sys.argv[2:]):
    data = path.read_bytes()
    out = re.sub(rb'(mi5_mat_\d+)(_on)?', rename, data)
    names = {m.decode() for m in re.findall(rb'mi5_mat_\d+', out)}
    missing = names - set(new)
    if missing: raise SystemExit(f'{path}: materials missing from the new export: {sorted(missing)}')
    path.write_bytes(out)
    changed = sum(a != b for a, b in zip(data.splitlines(), out.splitlines()))
    print(f'{path.name}: {len(re.findall(rb"mi5_mat_", data))} references, {changed} lines changed')

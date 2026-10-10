import bpy,json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1]
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
p=ROOT/'outputs/art/assets/mantis_lux/2026-10-05_2004_alien_decks_v03/models/checkpoints/mantis_lux_v03_review.blend'
bpy.ops.wm.open_mainfile(filepath=str(p))
r={'source':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'views':[],'helpers':[],'hull':[]}
for s in bpy.data.screens:
 for a in s.areas:
  if a.type=='VIEW_3D':
   v=a.spaces.active;r['views'].append({'screen':s.name,'clip_start':v.clip_start,'clip_end':v.clip_end,'distance':v.region_3d.view_distance,'overlay':v.overlay.show_overlays,'extras':v.overlay.show_extras})
for o in bpy.data.objects:
 if o.type in {'CAMERA','LIGHT'}:r['helpers'].append({'name':o.name,'type':o.type})
 if o.name.startswith('hull.') or o.name.startswith('armor.0.'):
  r['hull'].append({'name':o.name,'loc':list(o.location),'dims':list(o.dimensions),'verts':len(o.data.vertices),'modifiers':[(m.type,getattr(m,'thickness',None)) for m in o.modifiers]})
(R/'data/inspection.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))

from pathlib import Path
import json
from shapely.geometry import Polygon
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());B=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data';D=json.loads((B/'updated_proposal_final_v3.json').read_text());bridge=json.loads((B/'bridge_proposal_v3.json').read_text());local=Polygon(bridge['local_boundary']);out=[]
for group in D['plates'].values():
 for part in group['parts']:
  cells=[]
  for q in part['source_pieces']:
   g=Polygon(q['polygon']['boundary'],q['polygon']['holes'])
   if part['id']=='B26.inner.1':g=g.difference(local)
   cells.append((q,g))
  pairs=[]
  for i,(q,g) in enumerate(cells):
   for j,(v,h) in enumerate(cells[:i]):
    if g.is_empty or h.is_empty or g.distance(h)>1e-4:continue
    near=g.boundary.intersection(h.boundary.buffer(2e-5))
    if near.is_empty:continue
    lines=[near] if near.geom_type in ['LineString','LinearRing'] else list(getattr(near,'geoms',[]))
    pts=[list(x) for l in lines if l.geom_type in ['LineString','LinearRing'] and l.length>1e-3 for x in l.coords]
    if not pts:continue
    e=q['plane'];f=v['plane'];diffs=[abs((e[0]-f[0])*x[0]+(e[1]-f[1])*x[1]+e[2]-f[2]) for x in pts]
    pairs.append({'i':i,'j':j,'source_i':q['source'],'source_j':v['source'],'close_length':near.length,'max_z_difference_on_near_edge':max(diffs),'worst_xy':pts[diffs.index(max(diffs))]})
  pairs.sort(key=lambda q:q['max_z_difference_on_near_edge'],reverse=True)
  out.append({'part':part['id'],'pair_count':len(pairs),'worst10':pairs[:10]})
(R/'data/piece_interface_inspection.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))

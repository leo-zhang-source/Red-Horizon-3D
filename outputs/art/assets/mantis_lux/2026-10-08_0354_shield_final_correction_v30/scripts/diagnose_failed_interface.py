"""Read-only original input point diagnosis after stopped final build; never constructs a mesh."""
from pathlib import Path
import json,hashlib
from shapely.geometry import Polygon,Point
R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());P=json.loads((R/'data/parameters.json').read_text());D=json.loads((ROOT/P['proposal']).read_text());part=D['plates']['B14.shield.root.1']['parts'][0];xy=(572.4270629882812,-155.94488525390625);point=Point(xy);rows=[]
for i,s in enumerate(part['source_pieces']):
 g=Polygon(s['polygon']['boundary'],s['polygon']['holes']);e=s['plane'];rows.append({'index':i,'source':s['source'],'plane':e,'point_distance_to_piece_m':g.distance(point),'point_inside_piece':g.covers(point),'extrapolated_bottom_at_point':e[0]*xy[0]+e[1]*xy[1]+e[2]+.25,'piece_area':g.area,'piece_boundary':s['polygon']})
rows.sort(key=lambda r:r['point_distance_to_piece_m']);refs=json.loads((R/'data/inputs.json').read_text());bad=[]
for q in refs:
 h=hashlib.sha256()
 with (ROOT/q['path']).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 if h.hexdigest()!=q['sha256']:bad.append(q['path'])
out={'status':'single point input inspection only; no mesh compiler retry or model operation','xy':xy,'failed_spread_m':.07573994237563397,'nearest_pieces':rows[:8],'input_mismatches':bad,'candidate_exists':(R/P['candidate']).exists(),'compiled_mesh_exists':(R/'data/compiled_mesh.json').exists(),'scope_limit':'Actual incident compiler cell IDs were not dumped by the immutable script. This point-only original-input inspection does not prove which fallback/polygonization event selected a wrong field or authorize repair.'};(R/'data/failure_diagnosis.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='nearest_pieces'},indent=2));print(json.dumps([{k:v for k,v in x.items() if k not in ['piece_boundary','source']} for x in rows[:8]],indent=2))

import bpy,ast,json,hashlib
from pathlib import Path
B=Path(__file__).resolve().parents[1];A=json.loads((B/'data/source_audit.json').read_text());R=json.loads((B/'data/material_changes_v07.json').read_text())
T=ast.parse((B/'scripts/audit_v07.py').read_text())
for n in T.body:
 if isinstance(n,ast.FunctionDef):exec(compile(ast.Module(body=[n],type_ignores=[]),'audit','exec'))
bpy.ops.wm.open_mainfile(filepath=R['output']);bpy.context.view_layer.update();after=json.loads(json.dumps(snap(),default=str));allowedassign={x['object'] for x in R['assignments']};allowedsmooth={x['object'] for x in R['smoothing']};allowedbevel={x['object'] for x in R['bevels']}
v={'violations':[],'object_count_before':len(A['objects']),'object_count_after':len(after['objects']),'dimension_changes':{},'door_lowest_before':A['door_lowest'],'door_lowest_after':after['door_lowest'],'door_intrusions':after['door_intrusions'],'changed_original_materials':[]}
assert A['objects'].keys()==after['objects'].keys()
for n,b in A['objects'].items():
 a=after['objects'][n]
 for key in ['type','matrix','collections','hide_render','geometry','camera','light']:
  if b.get(key)!=a.get(key):v['violations'].append([n,key])
 for key,allowed in [('materials',allowedassign),('smooth',allowedsmooth),('modifiers',allowedbevel)]:
  if b.get(key)!=a.get(key) and n not in allowed:v['violations'].append([n,key])
 if a.get('bounds') and b.get('bounds'):
  delta=max(abs(x-y) for pa,pb in zip(a['bounds'],b['bounds']) for x,y in zip(pa,pb))
  if delta>1e-6:
   v['dimension_changes'][n]={'max_bbox_delta_m':delta,'before':b['bounds'],'after':a['bounds']}
   if n not in allowedbevel:v['violations'].append([n,'bounds'])
for n,b in A['materials'].items():
 if b!=after['materials'][n]:
  v['changed_original_materials'].append(n)
  if n not in ['Aircraft | main oxblood armor','Rubber | cracked tyre']:v['violations'].append([n,'shared material'])
for key in ['world','scene']:
 if A[key]!=after[key]:v['violations'].append(['Scene',key])
v['source_unchanged']=hashlib.sha256(Path(R['source']).read_bytes()).hexdigest()==R['source_sha256'];v['geometry_preserved']=all(b.get('geometry')==after['objects'][n].get('geometry') for n,b in A['objects'].items());v['passed']=not v['violations'] and not v['door_intrusions'] and v['source_unchanged'] and abs(v['door_lowest_before']-v['door_lowest_after'])<1e-6
(B/'data/validation_v07.json').write_text(json.dumps(v,indent=2));print(json.dumps(v,indent=2));assert v['passed']

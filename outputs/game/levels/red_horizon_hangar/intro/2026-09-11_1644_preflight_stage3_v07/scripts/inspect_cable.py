from pathlib import Path
import bpy,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
B=Path(__file__).resolve().parent.parent
obj=bpy.data.objects['PowerCable_ToAircraft']
def coord(v):
 p=obj.matrix_world@v
 return [p.x,p.z,-p.y]
r={'name':obj.name,'type':obj.type,'splines':[]}
if obj.type=='CURVE':
 r['bevel_depth']=obj.data.bevel_depth
 for s in obj.data.splines:
  points=[coord(p.co.xyz) for p in s.points] if s.type!='BEZIER' else [coord(p.co) for p in s.bezier_points]
  r['splines'].append({'type':s.type,'points':points,'order':s.order_u})
(B/'data/cable_source.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r))

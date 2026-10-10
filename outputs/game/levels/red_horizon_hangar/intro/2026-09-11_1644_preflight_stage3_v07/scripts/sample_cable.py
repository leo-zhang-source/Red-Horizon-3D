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
 from mathutils.geometry import interpolate_bezier
 sp=obj.data.splines[0]; sampled=[]
 for a,b in zip(sp.bezier_points,sp.bezier_points[1:]):
  sampled += [coord(v) for v in interpolate_bezier(a.co,a.handle_right,b.handle_left,b.co,25)][:-1]
 sampled.append(coord(sp.bezier_points[-1].co))
 r['sampled']=sampled
 for s in obj.data.splines:
  points=[coord(p.co.xyz) for p in s.points] if s.type!='BEZIER' else [coord(p.co) for p in s.bezier_points]
  r['splines'].append({'type':s.type,'points':points,'order':s.order_u})
(B/'data/cable_sampled.json').write_text(json.dumps(r,indent=2))
print(json.dumps(r))

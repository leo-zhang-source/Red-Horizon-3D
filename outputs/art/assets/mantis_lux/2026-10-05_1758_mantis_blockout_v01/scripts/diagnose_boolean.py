import sys,json,bmesh
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
c=box('diagnostic_cut',(300,-400,28),(140,320,80),None,'construction');bpy.context.view_layer.update()
bm=bmesh.new();bm.from_mesh(c.data);before=bm.calc_volume(signed=True);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));after=bm.calc_volume(signed=True);bm.to_mesh(c.data);bm.free()
counts={}
for name in ['hull.upper','hull.lower']:
 o=bpy.data.objects[name];bpy.context.view_layer.objects.active=o;mod=o.modifiers.new('diagnostic_boolean','BOOLEAN');mod.operation='DIFFERENCE';mod.object=c;mod.solver='EXACT';bpy.ops.object.modifier_apply(modifier=mod.name)
 hits=[]
 for x in [231,270,300,369]:
  for z in [-10,15,40,67]:
   ok,p,n,i=o.ray_cast(Vector((x,-500,z)),Vector((0,1,0)),distance=214)
   if ok:hits.append([x,z,list(p)])
 counts[name]=hits
(RUN/'data/boolean_diagnosis.json').write_text(json.dumps({'cutter_signed_volume_before':before,'after':after,'remaining_hits':counts},indent=2));print(before,after,counts)

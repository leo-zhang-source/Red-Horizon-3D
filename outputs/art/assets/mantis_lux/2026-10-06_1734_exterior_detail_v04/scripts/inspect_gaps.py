import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=str(RUN/'backups/source_v03.blend'));bpy.context.view_layer.update();d=bpy.context.evaluated_depsgraph_get();t=BVHTree.FromObject(bpy.data.objects['hull.upper'],d)
for y in [-500,-450,-400,-350,-300,-250,-200]:
 row=[]
 for x in [40,80,120,160,200,240,280,320]:
  h=t.ray_cast(Vector((x,y,1000)),Vector((0,0,-1)));row.append((x,None if h[0] is None else round(h[0].z,1)))
 print(y,row)
# Sample projection hits on original skin-only silhouette to identify holes; boundary source vertices.
from shell_geometry import skin
ob=skin('diagnostic_fullskin',[(.002,142),(.24,142),(.50,122),(.76,70),(1,8)],'diagnostic',None,7)
for v in ob.data.vertices:v.co*=1.5
bpy.context.view_layer.update();t2=BVHTree.FromObject(ob,bpy.context.evaluated_depsgraph_get());missing=[]
for y in range(-800,700,10):
 for x in range(-1100,1101,10):
  a=t.ray_cast(Vector((x,y,1000)),Vector((0,0,-1)));b=t2.ray_cast(Vector((x,y,1000)),Vector((0,0,-1)))
  if b[0] is not None and (a[0] is None or abs(a[0].z-b[0].z)>1):missing.append([x,y,b[0].z,None if a[0] is None else a[0].z])
(RUN/'data/source_gaps.json').write_text(json.dumps(missing));print('different upper samples',len(missing));print(missing[::max(1,len(missing)//15)])

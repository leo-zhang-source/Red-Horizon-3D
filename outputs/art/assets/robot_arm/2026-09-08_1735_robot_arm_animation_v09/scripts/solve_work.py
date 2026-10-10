import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from robot_common import *
res=[]
for a in [i*.25 for i in range(17)]:
 r=checked([a,0,0,0]);pts=[]
 for o in robot:
  if not o.name.startswith('Robot_ToolJaw'):continue
  g=geo(o)
  for v in g['vs']:
   for n in ['Aircraft_EngineCore.001','Aircraft_ExposedEngineRib.002','Aircraft_ExposedEngineRib.003']:
    h=bvh(airgeo[n]).find_nearest(v)
    if h[0] is not None:pts.append((h[3],o.name,n,list(v),list(h[0]),list(h[1])))
 r['nearest_contact']=min(pts);res.append(r)
 print(a,r['pass'],r['aircraft_intersections'],r['nearest_contact'],flush=True)
safe=[r for r in res if r['pass']]
assert safe
r=min(safe,key=lambda r:r['nearest_contact'][0]);setpose(r['angles']);tool=bpy.data.objects['CTRL_Robot_06_ToolRoll'];r['socket_local']=list(tool.matrix_world.inverted()@Vector(r['nearest_contact'][3]));r['target_contact']=r['nearest_contact'][4]
(B/'data/work_pose.json').write_text(json.dumps(r,indent=2));(B/'data/work_search.json').write_text(json.dumps(res,indent=2));print('WORK_SELECTED',r,flush=True)

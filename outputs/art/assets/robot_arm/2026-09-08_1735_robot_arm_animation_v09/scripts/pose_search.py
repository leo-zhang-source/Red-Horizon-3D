import bpy,math,json,itertools,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
B=Path(__file__).resolve().parents[1];P=next(p for p in B.parents if (p/'AGENTS.md').is_file())
bpy.ops.wm.open_mainfile(filepath=str(B/'backups/v08_frozen_input.blend'))
ctrl=[bpy.data.objects['CTRL_Robot_'+n] for n in ['02_BasePitch','03_Shoulder','04_Elbow','05_Wrist']]
robot=[o for o in bpy.data.objects if o.name.startswith('Robot_') and o.type=='MESH']
aircraft=[o for o in bpy.data.collections['Aircraft'].all_objects if o.type in {'MESH','CURVE'}]
bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();cache={}
for o in robot+aircraft:
 e=o.evaluated_get(dg);m=e.to_mesh();cache[o.name]=([v.co.copy() for v in m.vertices],[list(p.vertices) for p in m.polygons]);e.to_mesh_clear()
def geo(o):
 vs,ps=cache[o.name];mw=o.matrix_world;w=[mw@v for v in vs];return {'vs':w,'ps':ps,'lo':[min(v[k] for v in w) for k in range(3)],'hi':[max(v[k] for v in w) for k in range(3)],'bvh':None}
def bvh(g):
 if g['bvh'] is None:g['bvh']=BVHTree.FromPolygons(g['vs'],g['ps'],epsilon=0.00001)
 return g['bvh']
def box_overlap(a,b):return all(a['hi'][k]>b['lo'][k]+1e-5 and b['hi'][k]>a['lo'][k]+1e-5 for k in range(3))
airgeo={o.name:geo(o) for o in aircraft}; pairs=list(itertools.combinations(robot,2))
def hits(gs,baseline=set()):
 found=[]
 for a,b in pairs:
  key=tuple(sorted((a.name,b.name)))
  if key in baseline or a.parent==b.parent:continue
  ga,gb=gs[a.name],gs[b.name]
  if box_overlap(ga,gb) and bvh(ga).overlap(bvh(gb)):found.append(key)
 return found
basegeo={o.name:geo(o) for o in robot};baseline=set(hits(basegeo));
(B/'data/baseline_assembly_intersections.json').write_text(json.dumps(sorted(baseline),indent=2))
L0={k:(bpy.data.objects[f'Robot_{k}Hydraulic_BasePin'].matrix_world.translation-bpy.data.objects[f'Robot_{k}Hydraulic_RodPin'].matrix_world.translation).length for k in ['Shoulder','Elbow']}
def setpose(angles):
 for c,a in zip(ctrl,angles):c.rotation_euler.y=math.radians(a)
 bpy.context.view_layer.update()
def check(angles,full=True):
 setpose(angles);gs={o.name:geo(o) for o in robot};tool=bpy.data.objects['CTRL_Robot_06_ToolRoll'].matrix_world.translation;hyd={}
 for k in L0:
  d=(bpy.data.objects[f'Robot_{k}Hydraulic_BasePin'].matrix_world.translation-bpy.data.objects[f'Robot_{k}Hydraulic_RodPin'].matrix_world.translation).length
  hyd[k]={'distance':d,'ratio':d/L0[k],'overlap':1.24*L0[k]-d,'closed_end_clearance':d-.65*L0[k]-.05}
 ah=[]
 for n,g in gs.items():
  for an,ag in airgeo.items():
   if box_overlap(g,ag) and bvh(g).overlap(bvh(ag)):ah.append([n,an])
 sh=hits(gs,baseline)
 z=min(g['lo'][2] for g in gs.values());dist=math.hypot(tool.x-6.8,tool.y-3.7)
 return {'angles':list(angles),'min_z':z,'tool_position':list(tool),'tool_horizontal_distance_from_base':dist,'hydraulics':hyd,'aircraft_intersections':ah,'new_self_intersections':sh,'pass':z>=-.005 and not ah and not sh and dist<1.7 and all(h['closed_end_clearance']>=0 and h['overlap']>=.08 for h in hyd.values())}
initial=[(40,-30,-40,-70),(35,-25,-35,-65),(45,-35,-45,-75)]
rs=[]
for a in initial:
 r=check(a);rs.append(r);print('INITIAL',json.dumps(r),flush=True)
# Search angular neighborhood; evaluate the nearest safe candidates first.
if sum(r['pass'] for r in rs)<3:
 candidates=sorted(itertools.product([30,35,40,45,50],[-20,-25,-30,-35,-40],[-30,-35,-40,-45,-50],[-60,-65,-70,-75,-80]),key=lambda a:sum((x-y)**2 for x,y in zip(a,initial[0])))
 for a in candidates:
  if a in initial:continue
  r=check(a);rs.append(r)
  if len(rs)%20==0:print('SEARCH',len(rs),'passes',sum(r['pass'] for r in rs),'latest',r['angles'],r['new_self_intersections'],flush=True)
  if sum(r['pass'] for r in rs)>=3:break
(B/'data/pose_candidates.json').write_text(json.dumps({'baseline_hydraulic_lengths':L0,'candidates':rs,'test_method':'Evaluated modifier meshes. BVH triangle intersections and exact mesh minimum Z. Same rigid assembly and original v08 mating intersections excluded from self-collision new-pair test. Does not prove volumetric clearance.'},indent=2))
safe=[r for r in rs if r['pass']]
if not safe: print('STAGE1_NO_SAFE_POSE',flush=True);sys.exit(2)
chosen=min(safe,key=lambda r:r['tool_horizontal_distance_from_base']+.003*sum((x-y)**2 for x,y in zip(r['angles'],initial[0])))
(B/'data/selected_pose.json').write_text(json.dumps(chosen,indent=2));setpose(chosen['angles']);bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(B/'workfiles/RobotArm_v09_stage1_folded.blend'))
print('STAGE1_PASS',chosen,flush=True)

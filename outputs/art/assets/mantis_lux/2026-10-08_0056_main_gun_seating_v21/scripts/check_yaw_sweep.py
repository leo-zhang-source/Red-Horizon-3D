"""Read-only supplemental check of actual yaw geometry against full supplied context."""
from pathlib import Path
import bpy,json,sys,math,hashlib,time
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
I=json.loads((RUN/'data/inputs.json').read_text());candidate=Path(bpy.data.filepath);label=candidate.stem.split('_')[-1];T=time.monotonic()
def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];f=[tuple(t.vertices) for t in m.loop_triangles];e.to_mesh_clear();return {'name':o.name,'v':v,'f':f}
def tree(ds):
 v=[];f=[];names=[]
 for d in ds:
  offset=len(v);v+=d['v'];f +=[tuple(offset+i for i in t) for t in d['f']];names +=[d['name']]*len(d['f'])
 return BVHTree.FromPolygons(v,f,all_triangles=True),names
def optical_record(o):
 m=o.data
 return {'v':[list(p.co) for p in m.vertices],'edges':[list(e.vertices) for e in m.edges],'faces':[list(p.vertices) for p in m.polygons],'materials':[p.material_index for p in m.polygons],'slots':[a.name if a else None for a in m.materials],'modifier_count':len(o.modifiers)}
optics={n:optical_record(bpy.data.objects[n]) for n in I['groups']['rigid_body_only']}
yaw=bpy.data.objects['B14.laser.yaw'];Y=yaw.matrix_world.copy();moving=[geom(o) for o in bpy.data.objects if o.type=='MESH' and o.parent==yaw]
static=[geom(o) for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith(('B14.laser.','B15.laser.support.','B21.laser.support.')) and o.name not in I['mutable_ids']]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['baseline']['path']))
# The 22 restored objects remain surface-B owned; numerical context only.
static +=[geom(o) for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('ext.rcs.') or o.name in ['ext.repair_skin.upper','ext.repair_skin.lower'])]
st,sn=tree(static);poses=[]
for angle in sorted(set(range(-25,26,5))|{-12.5,12.5}):
 D=Y@Matrix.Rotation(math.radians(angle),4,'Z')@Y.inverted();ms=[dict(d,v=[D@v for v in d['v']]) for d in moving];mt,mn=tree(ms);pairs=st.overlap(mt)
 poses.append({'yaw':angle,'triangle_surface_pairs':len(pairs),'object_pairs':sorted(set((sn[a],mn[b]) for a,b in pairs))})
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['candidate']['path']));source={n:optical_record(bpy.data.objects[n]) for n in I['groups']['rigid_body_only']}
checks={'yaw_group_neighbor_surface_clear':all(not p['object_pairs'] for p in poses),'nine_optical_local_meshes_exact':optics==source,'nine_optical_no_modifiers':all(v['modifier_count']==0 for v in optics.values()) and all(v['modifier_count']==0 for v in source.values())}
out={'candidate':str(candidate.relative_to(ROOT)),'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'checks':checks,'passed':all(checks.values()),'yaw_group_objects':[d['name'] for d in moving],'neighbor_object_count':len(static),'poses':poses,'optical_modifier_counts':{n:v['modifier_count'] for n,v in optics.items()},'seconds':time.monotonic()-T,'limits':['Discrete 13 yaw poses, not continuous sweep','Triangle surface intersections do not prove absence of full solid containment','Reserved supply bores only; full conduit functional routing not built or verified']}
(RUN/'data'/('yaw_sweep_'+label+'.json')).write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2));assert out['passed'],'Supplementary yaw/optical check failed'

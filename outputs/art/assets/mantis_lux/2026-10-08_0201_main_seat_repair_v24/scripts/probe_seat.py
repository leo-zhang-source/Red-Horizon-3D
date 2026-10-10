"""P05 read-only actual geometry extraction; no creation, mutation, or model save."""
from pathlib import Path
import bpy,json,sys,hashlib,time,math,resource
from mathutils import Vector,Matrix
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
I=json.loads((RUN/'data/inputs.json').read_text());G=json.loads((RUN/'data/target_groups.json').read_text());T=time.monotonic()
for r in I.values():
 if isinstance(r,dict) and 'path' in r:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'],r
candidate=Path(bpy.data.filepath);assert candidate.resolve()==(ROOT/I['candidate']['path']).resolve()
def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[list(e.matrix_world@p.co) for p in m.vertices];f=[list(t.vertices) for t in m.loop_triangles];e.to_mesh_clear()
 return {'name':o.name,'parent':o.parent.name if o.parent else None,'matrix':[list(row) for row in o.matrix_world],'vertices':v,'triangles':f,'bounds':[[min(a[i] for a in v) for i in range(3)],[max(a[i] for a in v) for i in range(3)]]}
def region(o):
 v=[o.matrix_world@Vector(p) for p in o.bound_box];lo=[-250,-1100,-100];hi=[250,-450,400]
 return all(max(p[i] for p in v)>=lo[i] and min(p[i] for p in v)<=hi[i] for i in range(3))
def hull(points):
 points=sorted(set(tuple(p[:2]) for p in points));cross=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
 lo=[];up=[]
 for p in points:
  while len(lo)>=2 and cross(lo[-2],lo[-1],p)<=0:lo.pop()
  lo.append(p)
 for p in reversed(points):
  while len(up)>=2 and cross(up[-2],up[-1],p)<=0:up.pop()
  up.append(p)
 return lo[:-1]+up[:-1]
ids=sum(G.values(),[]);owned={n:geom(bpy.data.objects[n]) for n in ids if bpy.data.objects[n].type=='MESH'};roots={n:[list(row) for row in bpy.data.objects[n].matrix_world] for n in G['interface_roots']};mounts={n:[list(row) for row in bpy.data.objects[n].matrix_world] for n in ['laser.mount','weapon.0.mount','weapon.1.mount']}
context={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH' and o.name not in ids and region(o)}
Y=bpy.data.objects['B14.laser.yaw'].matrix_world.copy();yaw=[d for d in owned.values() if d['parent']=='B14.laser.yaw'];footprints={n:hull(d['vertices']) for n,d in owned.items()}
all_yaw=[]
for angle in sorted(set(range(-25,26,5))|{-12.5,12.5}):
 D=Y@Matrix.Rotation(math.radians(angle),4,'Z')@Y.inverted();v=[list(D@Vector(p)) for d in yaw for p in d['vertices']];footprints['yaw_'+str(angle)]=hull(v);all_yaw+=v
footprints['yaw_13_pose_convex_envelope']=hull(all_yaw)
footprints['static_ring_convex_envelope']=hull([p for n,d in owned.items() if n in ['B14.laser.foundation','B14.laser.bearing','B14.laser.bearing_inlay'] for p in d['vertices']])
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['v06']['path']));deck={n:geom(bpy.data.objects[n]) for n in ['hull.upper','ext.repair_skin.upper']}
restored={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('ext.rcs.') or o.name.startswith('ext.repair_skin.')) and region(o)}
out={'inputs':I,'roots':roots,'mounts':mounts,'owned':owned,'context':context,'source_deck':deck,'restored_context':restored,'projected_convex_domains':footprints,'context_region':[[-250,-1100,-100],[250,-450,400]],'limits':['convex domains conservatively enclose projections, not exact contact regions','13 yaw samples are not continuous sweep','no model changed or proposed lowering approved'],'seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
(RUN/'data/actual_geometry.json').write_text(json.dumps(out,separators=(',',':')))
for key in ['candidate','v06']:assert hashlib.sha256((ROOT/I[key]['path']).read_bytes()).hexdigest()==I[key]['sha256']
print(json.dumps({'owned':len(owned),'context':len(context),'restored_context':len(restored),'deck_triangles':{n:len(d['triangles']) for n,d in deck.items()},'part_bounds':{n:d['bounds'] for n,d in owned.items()},'seconds':out['seconds'],'rss_bytes':out['rss_bytes']},indent=2))

"""Read-only R3 inspection. Opens two frozen files, outputs JSON only, never saves .blend."""
from pathlib import Path
import bpy, json, math, hashlib, time, platform, resource
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parent.parent
INPUT=json.loads((RUN/'data/inputs.json').read_text())
T=time.monotonic()
def dump(name,data): (RUN/'data'/name).write_text(json.dumps(data,ensure_ascii=False,indent=2))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
 v=[tuple(o.matrix_world@x.co) for x in m.vertices];f=[tuple(p.vertices) for p in m.polygons];tri=[tuple(p.vertices) for p in m.loop_triangles]
 e.to_mesh_clear();return v,f,tri
def snap(o):
 d={'matrix':[list(r) for r in o.matrix_world],'parent':o.parent.name if o.parent else None,'hide':[o.hide_render,o.hide_viewport],'props':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in o.data.materials] if hasattr(o.data,'materials') else []}
 if o.type=='MESH': d['geometry_sha']=hashlib.sha256(repr(mesh(o)).encode()).hexdigest()
 return d
def tree(parts):
 vs=[];fs=[];owners=[]
 for name,(v,f,tr) in parts.items():
  off=len(vs);vs.extend(v);fs.extend(tuple(i+off for i in t) for t in tr);owners.extend([name]*len(tr))
 return BVHTree.FromPolygons(vs,fs,all_triangles=True),owners
def ray(trees,origin,direction,distance=2000):
 best=None
 for bv,owners in trees:
  p,n,i,d=bv.ray_cast(Vector(origin),Vector(direction),distance)
  if p is not None and (best is None or d<best['distance']):best={'point':list(p),'distance':d,'object':owners[i]}
 return best
baseline=INPUT['baseline'];candidate=INPUT['candidate']
for entry in [baseline,candidate]: assert sha(ROOT/entry['path'])==entry['sha256'],entry['path']
bpy.ops.wm.open_mainfile(filepath=str(ROOT/baseline['path']))
source={o.name:snap(o) for o in bpy.data.objects if o.name in INPUT['protected_ids']}
shell_parts={o.name:mesh(o) for o in bpy.data.objects if o.name in ['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower']}
shell_tree=tree(shell_parts)
bpy.ops.wm.open_mainfile(filepath=str(ROOT/candidate['path']))
objects={o.name:snap(o) for o in bpy.data.objects if o.name in source}
protection={'source_count':len(source),'missing':[n for n in source if n not in objects],'changed':[n for n in source if n in objects and source[n]!=objects[n]],'scope':'geometry/world matrix/parent/material slots/hide/properties; file hashes cover no input writes; material node values not independently compared'}
parts={o.name:mesh(o) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('B14.core.')}
context={o.name:mesh(o) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(('B14.spear.','B14.shield.','B14.shoulder.','B14.spine.'))}
context_tree=tree(context)
manifest=[]
for name,(v,f,tr) in parts.items():
 edges={}
 for face in f:
  for a,b in zip(face,face[1:]+face[:1]):k=tuple(sorted((a,b)));edges[k]=edges.get(k,0)+1
 area=[(Vector(v[t[1]])-Vector(v[t[0]])).cross(Vector(v[t[2]])-Vector(v[t[0]])).length*.5 for t in tr]
 o=bpy.data.objects[name]
 manifest.append({'id':o.get('asset_id',name),'name':name,'parent':o.parent.name if o.parent else None,'aabb':[[min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]],'r_min':min(math.hypot(p[0],p[1]+67.5) for p in v),'r_max':max(math.hypot(p[0],p[1]+67.5) for p in v),'triangles':len(tr),'boundary_edges':sum(n==1 for n in edges.values()),'nonmanifold_edges':sum(n!=2 for n in edges.values()),'zero_area_triangles':sum(a<1e-8 for a in area),'materials':[m.name for m in o.data.materials if m]})
# Evaluate downward support candidates on actual base faces, not the entire optical opening.
contacts=[]
for name,(vs,faces,tr) in parts.items():
 if not name.startswith('B14.core.base.'):continue
 # Actual lower shell-facing faces: classify by geometric cross product, independent of source winding.
 for face in faces:
  pts=[Vector(vs[i]) for i in face]
  center=sum(pts,Vector())/len(pts)
  radial=math.hypot(center.x,center.y+67.5)
  # Outer lower return spans radii 179..192; record samples whether contact is valid or not.
  if radial<178 or max(p.z for p in pts)>225:continue
  for p in [center,*pts]:
   h=ray([shell_tree],(p.x,p.y,500),(0,0,-1),800)
   if h: contacts.append({'object':name,'sample':list(p),'shell':h['object'],'gap_z':p.z-h['point'][2]})
# Brace underside/inner/outer interface samples to nearest actual supporting core surfaces.
brace_contacts=[]
support_parts={n:g for n,g in parts.items() if n.startswith(('B14.core.base.','B14.core.pressure.','B14.core.basin.'))}
support_bv,support_owners=tree(support_parts)
for n,(v,f,tr) in parts.items():
 if not n.startswith('B14.core.brace.') or '.inset.' in n:continue
 samples=[]
 for face in f:
  pp=[Vector(v[i]) for i in face];c=sum(pp,Vector())/len(pp)
  for p in [c]:
   q,normal,index,d=support_bv.find_nearest(p)
   samples.append({'point':list(p),'nearest_object':support_owners[index],'nearest_point':list(q),'distance':d})
 brace_contacts.append({'object':n,'face_center_samples':samples,'note':'Distance distribution is diagnosis only; support faces need explicit classification, no minimum-only pass.'})
# Actual emitter segment outer radial faces: sample mid-angle and edges, at three heights; test 300m first path.
emission=[]
for r in manifest:
 if not r['name'].startswith('B14.core.emitter.'):continue
 v=parts[r['name']][0];outer=[p for p in v if math.hypot(p[0],p[1]+67.5)>r['r_max']-.02]
 angles=sorted(math.atan2(p[1]+67.5,p[0]) for p in outer)
 # unwrap across -pi/pi seam
 if angles[-1]-angles[0]>math.pi:angles=sorted(a if a>=0 else a+math.tau for a in angles)
 for a in [angles[0]+.001,(angles[0]+angles[-1])/2,angles[-1]-.001]:
  for z in [r['aabb'][0][2]+.05,sum([r['aabb'][0][2],r['aabb'][1][2]])/2,r['aabb'][1][2]-.05]:
   rr=r['r_max']+.02;o=(rr*math.cos(a),-67.5+rr*math.sin(a),z);d=(math.cos(a),math.sin(a),0)
   emission.append({'emitter':r['name'],'angle_deg':math.degrees(a)%360,'origin':o,'hit':ray([shell_tree,context_tree],o,d,300)})
allv=[p for v,f,tr in parts.values() for p in v]
root=bpy.data.objects['B14.core.root']
result={'input':candidate,'environment':{'blender':bpy.app.version_string,'binary':bpy.app.binary_path,'platform':platform.platform(),'processor':platform.processor(),'render_engine':bpy.context.scene.render.engine,'addons':list(bpy.context.preferences.addons.keys())},'core_root_world':list(root.matrix_world.translation),'module_objects':len(parts),'triangles':sum(len(g[2]) for g in parts.values()),'module_aabb':[[min(p[i] for p in allv) for i in range(3)],[max(p[i] for p in allv) for i in range(3)]],'source_shell_includes':list(shell_parts),'protection':protection,'objects':manifest,'base_lower_surface_samples':contacts,'brace_support_samples':brace_contacts,'emission_rays':emission,'emission_blocked':sum(r['hit'] is not None for r in emission),'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'limitations':['No design acceptance from numbers','Contact face samples are diagnostic; intended bearing surfaces must be identified','300m emission path only against restored source shell and current R3 armor/spines; own braces and other modules separately require final fit','No model writes or repairs performed']}
dump('inspection_r3.json',result)
dump('scene_manifest.json',{'source':candidate,'objects':manifest,'protected_ids':INPUT['protected_ids'],'read_only':True})
for entry in [baseline,candidate]: assert sha(ROOT/entry['path'])==entry['sha256']
print(json.dumps({'objects':len(parts),'triangles':result['triangles'],'missing_protected':protection['missing'],'changed_protected':protection['changed'],'emission_blocked':result['emission_blocked'],'seconds':result['seconds']}))

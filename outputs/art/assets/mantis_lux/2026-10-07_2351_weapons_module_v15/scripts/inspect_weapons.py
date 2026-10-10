"""Read-only: snapshot R3 and v06; no scene edits or blend saves. P approval required."""
from pathlib import Path
import bpy, json, hashlib, math, time, platform, resource
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parent.parent
IN=json.loads((RUN/'data/inputs.json').read_text()); T=time.monotonic()
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
for ref in [IN['baseline'],IN['candidate'],IN['planning_contract'],IN['design_brief']]+IN['design_references']+IN['release_files']:
 assert sha(ROOT/ref['path'])==ref['sha256'],ref['path']
assert Path(bpy.data.filepath).resolve()==(ROOT/IN['candidate']['path']).resolve()
def plain(m): return [list(r) for r in m]
def snap(o):
 d={'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'matrix':plain(o.matrix_world),'local_basis':plain(o.matrix_basis),'parent_inverse':plain(o.matrix_parent_inverse),'properties':{k:str(o[k]) for k in o.keys()},'materials':[s.material.name if s.material else None for s in o.material_slots]}
 if o.type=='MESH':
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m=e.to_mesh();m.calc_loop_triangles()
  d.update(vertices=[list(e.matrix_world@v.co) for v in m.vertices],triangles=[list(t.vertices) for t in m.loop_triangles],polygon_indices=[t.polygon_index for t in m.loop_triangles],local_vertices=[list(v.co) for v in m.vertices],polygons=[list(p.vertices) for p in m.polygons])
  e.to_mesh_clear()
 return d
def bounds(v):return [[min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]] if v else None
def tree(records):
 v=[];f=[];names=[]
 for d in records:
  if not d.get('vertices'):continue
  offset=len(v);v.extend(d['vertices']);f.extend([[offset+i for i in t] for t in d['triangles']]);names.extend([d['name']]*len(d['triangles']))
 return BVHTree.FromPolygons(v,f,all_triangles=True),names
r3={o.name:snap(o) for o in bpy.data.objects}; weapon_names=[n for n in r3 if n.startswith(('B14.laser.','B14.turret0.','B14.turret1.'))]
env={'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'platform':platform.platform(),'engine':bpy.context.scene.render.engine,'cycles_device':bpy.context.scene.cycles.device,'addons':list(bpy.context.preferences.addons.keys())}
# Reading v06 replaces in-memory scene only; no library linking or data saving.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/IN['baseline']['path']))
base_names=['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower','laser.mount','weapon.0.mount','weapon.1.mount']
base_names += [o.name for o in bpy.data.objects if o.name.startswith('ext.rcs.')]
base={n:snap(bpy.data.objects[n]) for n in base_names if n in bpy.data.objects}
roof,_=tree([d for n,d in base.items() if n in ['hull.upper','ext.repair_skin.upper']])
static_records=[d for n,d in r3.items() if d.get('vertices') and not n.startswith(('B14.laser.','B14.turret0.','B14.turret1.')) and (n.startswith('B14.') or n.startswith('ext.entry.') or n.startswith('hull.'))]
static_records += [d for n,d in base.items() if n.startswith(('ext.rcs.','ext.repair_skin.'))]
static,static_names=tree(static_records)
def ray_z(bvh,x,y,up=False):
 hit=bvh.ray_cast(Vector((x,y,-3000 if up else 3000)),Vector((0,0,1 if up else -1)),6000)
 return list(hit[0]) if hit[0] is not None else None
report={'environment':env,'candidate':IN['candidate'],'baseline':IN['baseline'],'scene_objects':len(r3),'weapon_objects':len(weapon_names),'weapon_triangles':sum(len(r3[n].get('triangles',[])) for n in weapon_names),'mount_checks':{},'weapons':{},'limits':['Only six sampled poses per weapon, not continuous swept collision.','Triangle surface overlap does not certify solid containment or full contact area.','Contact cap samples identify actual lower faces; unknown openings are not silently exempted.','No rendered R3 visual verdict in this inspect.']}
for n in ['laser.mount','weapon.0.mount','weapon.1.mount']:
 err=max(abs(r3[n]['matrix'][i][j]-base[n]['matrix'][i][j]) for i in range(4) for j in range(4));report['mount_checks'][n]={'max_matrix_difference':err,'within_1e_5':err<=1e-5,'matrix':r3[n]['matrix']}
for label in ['laser','turret0','turret1']:
 prefix='B14.'+label+'.'; objs=[r3[n] for n in weapon_names if n.startswith(prefix)]
 pl=r3[prefix+'fitted_plinth']; pmat=Matrix(r3[prefix+'platform']['matrix']); inv=pmat.inverted()
 # Largest-radius lower loop is actual bottom rim, not all vertices of plinth.
 radial=[math.hypot((inv@Vector(v)).x,(inv@Vector(v)).y) for v in pl['vertices']]; mx=max(radial)
 bottom_ids=[i for i,r in enumerate(radial) if r>mx-0.02]
 bottom_polys=[i for i,poly in enumerate(pl['polygons']) if len(poly)>4 and set(poly).issubset(set(bottom_ids))]
 cap=dict(pl);cap['triangles']=[t for t,pi in zip(pl['triangles'],pl['polygon_indices']) if pi in bottom_polys]
 cap_tree,_=tree([cap]);contact=[]
 for i in bottom_ids:
  p=pl['vertices'][i];q=ray_z(roof,p[0],p[1]);contact.append({'kind':'bottom_rim_vertex','index':i,'point':p,'hull_hit':q,'gap_m':p[2]-q[2] if q else None})
 lo,hi=bounds(pl['vertices'])
 for ix in range(1,20):
  for iy in range(1,20):
   x=lo[0]+(hi[0]-lo[0])*ix/20;y=lo[1]+(hi[1]-lo[1])*iy/20;p=ray_z(cap_tree,x,y,True);q=ray_z(roof,x,y)
   if p:contact.append({'kind':'bottom_cap_grid','point':p,'hull_hit':q,'gap_m':p[2]-q[2] if q else None})
 vals=sorted(c['gap_m'] for c in contact if c['gap_m'] is not None)
 summary={'samples':len(contact),'hits':len(vals),'missing_hull':sum(c['gap_m'] is None for c in contact),'min':min(vals) if vals else None,'median':vals[len(vals)//2] if vals else None,'p95':vals[int(.95*(len(vals)-1))] if vals else None,'max':max(vals) if vals else None,'outside_abs_0_02':sum(abs(v)>.02 for v in vals)}
 # Pose transforms applied to copied vertices only. Blender objects stay untouched.
 yaw=r3[prefix+'yaw'];pitch=r3[prefix+'pitch'];Y=Matrix(yaw['matrix']);Q=Matrix(pitch['matrix']);poses=[];allpts=[]
 pitchobjs=[d for d in objs if d['parent']==prefix+'pitch' and d.get('vertices')]
 yokeobjs=[d for d in objs if d['parent']==prefix+'yaw' and d.get('vertices')]
 fixedobjs=[d for d in objs if d['parent']==prefix+'platform' and d.get('vertices')]
 for yd in [-25,0,25]:
  for pd in [0,20]:
   dy=Y@Matrix.Rotation(math.radians(yd),4,'Z')@Y.inverted();dp=dy@Q@Matrix.Rotation(math.radians(-pd),4,'X')@Q.inverted()
   def moved(d,m):return dict(d,vertices=[list(m@Vector(v)) for v in d['vertices']])
   moving=[moved(d,dp) for d in pitchobjs]; support=[moved(d,dy) for d in yokeobjs]+fixedobjs
   pts=[v for d in moving for v in d['vertices']];allpts.extend(pts);body,body_names=tree(moving);support_tree,support_names=tree(support)
   pairs=static.overlap(body);selfpairs=support_tree.overlap(body)
   bypair=sorted(set((support_names[i],body_names[j]) for i,j in selfpairs))
   poses.append({'yaw_deg':yd,'elevation_deg':pd,'body_bounds':bounds(pts),'neighbor_triangle_pairs':len(pairs),'neighbor_objects':sorted(set(static_names[i] for i,j in pairs)),'support_intersections':bypair,'support_triangle_pairs':len(selfpairs),'support_note':'Trunnion/yoke design joins listed explicitly; optical/body intersections require classification, not blanket exclusion.'})
 report['weapons'][label]={'bounds':bounds([v for d in objs for v in d.get('vertices',[])]),'platform_matrix':r3[prefix+'platform']['matrix'],'yaw_matrix':yaw['matrix'],'pitch_matrix':pitch['matrix'],'bottom_cap_polygons':bottom_polys,'contact_summary':summary,'contact_samples':contact,'poses':poses,'sampled_moving_envelope':bounds(allpts),'materials':sorted(set(m for d in objs for m in d['materials'] if m)),'supply_named_objects':[d['name'] for d in objs if any(t in d['name'].lower() for t in ['power','feed','cable','conduit'])]}
report['protected_context_absent_in_R3']=[n for n in base if n not in r3]
report['elapsed_seconds']=time.monotonic()-T;report['peak_rss_bytes_macos']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
report['source_hashes_unchanged']=all(sha(ROOT/IN[k]['path'])==IN[k]['sha256'] for k in ['baseline','candidate'])
(RUN/'data/inspection_r3.json').write_text(json.dumps(report,indent=2))
manifest={'candidate':IN['candidate'],'objects':[{k:v for k,v in r3[n].items() if k not in ['vertices','triangles','local_vertices','polygons','polygon_indices']} for n in weapon_names]}
(RUN/'data/scene_manifest.json').write_text(json.dumps(manifest,indent=2))
(RUN/'data/weapon_geometry_snapshot.json').write_text(json.dumps({n:r3[n] for n in weapon_names},separators=(',',':')))
print(json.dumps({k:v for k,v in report.items() if k!='weapons'},indent=2))
for label,d in report['weapons'].items():print(label,json.dumps({'contacts':d['contact_summary'],'pose_neighbor_pairs':[p['neighbor_triangle_pairs'] for p in d['poses']],'support_pairs':[p['support_triangle_pairs'] for p in d['poses']]}))

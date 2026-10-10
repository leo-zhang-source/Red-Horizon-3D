"""P01 B_SURFACE read-only R3 diagnosis. No create/remove/transform/save/render APIs."""
import sys,json,math,hashlib,time,resource,platform
from pathlib import Path
sys.dont_write_bytecode=True
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
OWN=json.loads((RUN/'data/ownership.json').read_text());IDS=[r['name'] for r in OWN['owned']]
PLAN=ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01'
INP=json.loads((PLAN/'data/inputs.json').read_text());BASE=ROOT/INP['baseline']['path'];CAND=ROOT/next(x['path'] for x in INP['candidate_inventory'] if 'r3.blend' in x['path'])
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hash_before={str(p.relative_to(ROOT)):sha(p) for p in [BASE,CAND]};started=time.monotonic()
def digest(d):return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def record(o):
 d={'type':o.type,'world':[list(row) for row in o.matrix_world],'local':[list(row) for row in o.matrix_basis],'parent':o.parent.name if o.parent else None,'props':{k:str(v) for k,v in o.items()},'visibility':[o.hide_render,o.hide_viewport,o.hide_get()]}
 if hasattr(o.data,'materials'):d['materials']=[m.name if m else None for m in o.data.materials]
 if o.type=='MESH':
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();d['mesh']=digest({'verts':[list(v.co) for v in m.vertices],'faces':[list(p.vertices) for p in m.polygons],'materials':[p.material_index for p in m.polygons]});e.to_mesh_clear()
 if o.type=='FONT':d['font']=[o.data.body,o.data.size,o.data.extrude]
 if o.type=='LIGHT':d['light']=[o.data.type,o.data.energy,list(o.data.color)]
 if o.type=='CAMERA':d['camera']=[o.data.type,o.data.lens,o.data.ortho_scale,o.data.clip_start,o.data.clip_end]
 return d

def geometry(o,topology=False):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[list(o.matrix_world@x.co) for x in m.vertices];f=[list(t.vertices) for t in m.loop_triangles];top={}
 if topology:
  bm=bmesh.new();bm.from_mesh(m);top={'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'boundary_edges':sum(e.is_boundary for e in bm.edges),'degenerate_faces':sum(f.calc_area()<1e-7 for f in bm.faces)};bm.free()
 out={'vertices':v,'triangles':f,'aabb':[[min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]] if v else None,'surface_area_m2':sum(p.area for p in m.polygons),'topology':top};e.to_mesh_clear();return out

def tree(records):
 v=[];f=[];owner=[]
 for n,g in records.items():
  off=len(v);v.extend(g['vertices']);f.extend([tuple(off+i for i in p) for p in g['triangles']]);owner.extend([n]*len(g['triangles']))
 return BVHTree.FromPolygons(v,f,all_triangles=True),owner

def ray(bvh,origin,direction,length=4000):
 t,owners=bvh;p,n,i,d=t.ray_cast(Vector(origin),Vector(direction),length)
 return {'point':list(p),'normal':list(n),'object':owners[i],'distance':d} if p is not None else None

def surface_z(bvh,x,y,upper=True):
 hit=ray(bvh,(x,y,2000 if upper else -2000),(0,0,-1 if upper else 1))
 return hit

def summary(nums):
 if not nums:return None
 a=sorted(nums);return {'count':len(a),'min':a[0],'p50':a[len(a)//2],'p95':a[int((len(a)-1)*.95)],'max':a[-1],'abs_over_002':sum(abs(x)>.02 for x in a)}

# R3 is loaded by the command; assert identity before extracting immutable arrays.
assert Path(bpy.data.filepath).resolve()==CAND.resolve()
bpy.context.view_layer.update()
candidate_names=set(bpy.data.objects.keys())
cand_records={n:record(bpy.data.objects[n]) for n in OWN['protected_ids'] if n in bpy.data.objects}
cand_geom={o.name:geometry(o,o.name in IDS) for o in bpy.data.objects if o.type=='MESH'}
owned={n:cand_geom[n] for n in IDS if n in cand_geom}
raw={}
for n in IDS:
 o=bpy.data.objects.get(n)
 if o is None or o.type!='MESH':continue
 bm=bmesh.new();bm.from_mesh(o.data);boundary=sorted({v.index for e in bm.edges if e.is_boundary for v in e.verts});bm.free()
 raw[n]={'vertices':[list(o.matrix_world@v.co) for v in o.data.vertices],'boundary_indices':boundary,'modifiers':[(m.name,m.type) for m in o.modifiers]}
# Read original source without appending anything to the candidate.
bpy.ops.wm.open_mainfile(filepath=str(BASE));bpy.context.view_layer.update()
source_records={n:record(bpy.data.objects[n]) for n in OWN['protected_ids']}
restore={n:geometry(bpy.data.objects[n],True) if bpy.data.objects[n].type=='MESH' else {'type':bpy.data.objects[n].type} for n in OWN['restore_protected_ids']}
source_shell={n:geometry(bpy.data.objects[n],True) for n in ['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower']}
upper=tree({n:g for n,g in source_shell.items() if 'upper' in n});lower=tree({n:g for n,g in source_shell.items() if 'lower' in n});bare_upper=tree({'hull.upper':source_shell['hull.upper']});bare_lower=tree({'hull.lower':source_shell['hull.lower']})
missing=[n for n in OWN['protected_ids'] if n not in cand_records];changed=[n for n in cand_records if cand_records[n]!=source_records[n]]
# The composite scene is diagnostic in-memory geometry, not a restored scene.
composite=dict(cand_geom)
for n,g in restore.items():
 if 'vertices' in g:composite[n]=g
obstacles=tree(composite)
# Compare bare roof queries with complete preserved source including repair skins.
patch_samples=[]
for n,g in source_shell.items():
 if not n.startswith('ext.'):continue
 lo,hi=g['aabb'];up='upper' in n
 for ix in range(21):
  for iy in range(21):
   x=lo[0]+(hi[0]-lo[0])*ix/20;y=lo[1]+(hi[1]-lo[1])*iy/20
   bare=surface_z(bare_upper if up else bare_lower,x,y,up);full=surface_z(upper if up else lower,x,y,up)
   if full and (not bare or abs(full['point'][2]-bare['point'][2])>.02):patch_samples.append({'source_patch':n,'xy':[x,y],'bare':bare,'complete':full})
# Dense rays derive the actual interior polygon at the most rearward lip plane.
aperture=[]
for side in [-1,1]:
 n='B14.drive.lip.'+str(side);v=owned[n]['vertices'];front=min(p[1] for p in v)
 pts=sorted(set((round(p[0],5),round(p[2],5)) for p in v if abs(p[1]-front)<.0002))
 outer_idx=convex_hull_2d([Vector(p) for p in pts]);outer_set={pts[i] for i in outer_idx};innerpts=[p for p in pts if p not in outer_set];inner=[innerpts[i] for i in convex_hull_2d([Vector(p) for p in innerpts])]
 area=sum(inner[i][0]*inner[(i+1)%len(inner)][1]-inner[(i+1)%len(inner)][0]*inner[i][1] for i in range(len(inner)))
 if area<0:inner.reverse()
 def inside(x,z):return all((b[0]-a[0])*(z-a[1])-(b[1]-a[1])*(x-a[0])>=-1e-4 for a,b in zip(inner,inner[1:]+inner[:1]))
 x0,x1=min(p[0] for p in inner),max(p[0] for p in inner);z0,z1=min(p[1] for p in inner),max(p[1] for p in inner)
 coords=[]
 for ix in range(math.ceil((x1-x0)/2)+1):
  x=x0+(x1-x0)*ix/math.ceil((x1-x0)/2)
  for iz in range(math.ceil((z1-z0)/2)+1):
   z=z0+(z1-z0)*iz/math.ceil((z1-z0)/2)
   if inside(x,z):coords.append((x,z,'interior'))
 for a,b in zip(inner,inner[1:]+inner[:1]):
  for j in range(21):coords.append((a[0]+(b[0]-a[0])*j/20,a[1]+(b[1]-a[1])*j/20,'boundary'))
 hits=[]
 for x,z,kind in coords:
  hit=ray(obstacles,(x,front-.005,z),(0,-1,0),500)
  if hit:hits.append({'origin':[x,front-.005,z],'kind':kind,'hit':hit})
 aperture.append({'side':side,'front_y':front,'inner_polygon_xz':inner,'visible_width':x1-x0,'visible_height':z1-z0,'ray_count':len(coords),'blocked_count':len(hits),'hits':hits})
# Explicit root-boundary sampling, with full point tables and no min-only pass.
contacts={}
for n,g in raw.items():
 vv=g['vertices'];idx=[];kind=''
 if '.fin.' in n or n in ['B14.spine.bow','B14.spine.stern']:
  idx=g['boundary_indices'];kind='raw shell perimeter: proposed bearing/transition boundary, must classify and correct'
 elif '.drive.shoulder.' in n:
  idx=g['boundary_indices'];kind='raw shoulder perimeter; rear aperture rim is a functional free edge, anterior/lateral shell contacts require separate review'
 elif '.drive.keel.' in n:
  ymax=max(p[1] for p in vv);idx=[i for i,p in enumerate(vv) if abs(p[1]-ymax)<1e-4];kind='anterior keel section relative lower shell, proposed load path'
 else:continue
 rows=[]
 for i in idx:
  p=vv[i];up='.keel.' not in n;hit=surface_z(upper if up else lower,p[0],p[1],up)
  rows.append({'vertex_index':i,'point':p,'source_hit':hit,'signed_gap_z_m':p[2]-hit['point'][2] if hit else None})
 contacts[n]={'classification':kind,'summary':summary([r['signed_gap_z_m'] for r in rows if r['signed_gap_z_m'] is not None]),'no_source_surface':sum(r['source_hit'] is None for r in rows),'points':rows}
# Archive exact geometry for the 4 source shells and 22 restore objects for method review.
(RUN/'data/source_shell_geometry.json').write_text(json.dumps(source_shell))
(RUN/'data/restore_geometry.json').write_text(json.dumps(restore))
(RUN/'data/contact_diagnosis.json').write_text(json.dumps(contacts,indent=2))
(RUN/'data/aperture_diagnosis.json').write_text(json.dumps(aperture,indent=2))
(RUN/'data/patch_sampling_diagnosis.json').write_text(json.dumps(patch_samples,indent=2))
metrics={n:{k:v for k,v in g.items() if k not in ['vertices','triangles']}|{'vertices':len(g['vertices']),'triangles':len(g['triangles'])} for n,g in owned.items()}
report={'scope':'read-only R3 B_SURFACE diagnosis against original v06 complete shell; no modeling/no render/no save','owned_expected':len(IDS),'owned_meshes':len(owned),'owned_present':sum(n in candidate_names for n in IDS),'objects':metrics,'protected_count':len(OWN['protected_ids']),'missing_protected':missing,'changed_present_protected':changed,'restore_objects':{n:{k:v for k,v in g.items() if k not in ['vertices','triangles']} for n,g in restore.items()},'patch_changed_samples':len(patch_samples),'aperture_summary':[{k:v for k,v in a.items() if k!='hits'} for a in aperture],'contact_summaries':{n:{k:v for k,v in c.items() if k!='points'} for n,c in contacts.items()},'source_hashes_before':hash_before,'source_hashes_after':{str(p.relative_to(ROOT)):sha(p) for p in [BASE,CAND]},'environment':{'version':bpy.app.version_string,'binary':bpy.app.binary_path,'platform':platform.platform(),'renderer':bpy.context.scene.render.engine},'performance':{'elapsed_seconds':time.monotonic()-started,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},'visual_status':'not_run; requires registered read-only preview rendering and actual comparison'}
assert report['source_hashes_before']==report['source_hashes_after']
(RUN/'data/inspect_result.json').write_text(json.dumps(report,indent=2));print(json.dumps({'owned_meshes':len(owned),'missing_protected':missing,'changed_protected':changed,'patch_changed_samples':len(patch_samples),'rays':[(a['ray_count'],a['blocked_count']) for a in aperture],'performance':report['performance']}))

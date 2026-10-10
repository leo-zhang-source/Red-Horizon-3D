"""Independent actual candidate check; no model edits/saves. Uses actual bottom surfaces."""
from pathlib import Path
import bpy,bmesh,sys,json,math,hashlib,time,resource
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from scene_records import snapshot
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
I=json.loads((RUN/'data/inputs.json').read_text());candidate=Path(bpy.data.filepath);label=candidate.stem.split('_')[-1];T=time.monotonic()
def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();d={'name':o.name,'parent':o.parent.name if o.parent else None,'v':[e.matrix_world@v.co for v in m.vertices],'f':[tuple(t.vertices) for t in m.loop_triangles]};e.to_mesh_clear();return d
def tree(ds):
 v=[];f=[];names=[]
 for d in ds:
  off=len(v);v+=d['v'];f +=[tuple(off+i for i in t) for t in d['f']];names +=[d['name']]*len(d['f'])
 return BVHTree.FromPolygons(v,f,all_triangles=True),names
def bbox(points):return [[min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]]
now=snapshot();geo={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH'};mats={o.name:o.matrix_world.copy() for o in bpy.data.objects};owned=[n for n in geo if n in I['allowed_ids'] or n.startswith('B15.laser.support.')];topology=[]
for n in owned:
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());em=e.to_mesh();bm=bmesh.new();bm.from_mesh(em);topology.append({'name':n,'modifiers':[m.type for m in o.modifiers],'basis':'evaluated_mesh','nonmanifold_edges':sum(not e0.is_manifold for e0 in bm.edges),'bad_edges':[{'vertices':[list(o.matrix_world@v.co) for v in ed.verts],'faces':len(ed.link_faces)} for ed in bm.edges if not ed.is_manifold],'degenerate_faces':sum(f.calc_area()<1e-7 for f in bm.faces)});bm.free();e.to_mesh_clear()
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['candidate']['path']));source=snapshot()
non_target=[n for n in source['objects'] if n not in I['allowed_ids']];differences=[n for n in non_target if now['objects'].get(n)!=source['objects'][n]]
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['baseline']['path']));base={n:geom(bpy.data.objects[n]) for n in ['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower']};base.update({o.name:geom(o) for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('ext.rcs.')});roof,_=tree([base[n] for n in ['hull.upper','ext.repair_skin.upper']]);mountdiff={n:max(abs(mats[n][i][j]-bpy.data.objects[n].matrix_world[i][j]) for i in range(4) for j in range(4)) for n in ['laser.mount','weapon.0.mount','weapon.1.mount']}
# Independently select downward-facing evaluated pad triangles by geometry normal.
pad=geo['B14.laser.fitted_plinth'];samples=[];downfaces=[]
for ti,t in enumerate(pad['f']):
 a,b,c=[pad['v'][i] for i in t];normal=(b-a).cross(c-a)
 if normal.z>=-1e-8:continue
 downfaces.append(ti)
 for w in [(1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(.5,0,.5),(0,.5,.5),(1/3,1/3,1/3),(.6,.2,.2),(.2,.6,.2),(.2,.2,.6)]:
  p=a*w[0]+b*w[1]+c*w[2];hit=roof.ray_cast(Vector((p.x,p.y,3000)),Vector((0,0,-1)),6000)[0];samples.append({'face':ti,'point':list(p),'roof_hit':list(hit) if hit else None,'gap':p.z-hit.z if hit else None})
vals=[s['gap'] for s in samples if s['gap'] is not None];badcontact=[s for s in samples if s['gap'] is None or abs(s['gap'])>.02]
static=[d for n,d in geo.items() if not n.startswith(('B14.laser.','B15.laser.support.')) and (n.startswith(('B14.','hull.','ext.entry.')))]
static +=[d for n,d in base.items() if n.startswith(('ext.repair_skin.','ext.rcs.'))];st,stnames=tree(static)
pitchid='B14.laser.pitch';yawid='B14.laser.yaw';Q=mats[pitchid];Y=mats[yawid]
moving=[d for d in geo.values() if d['parent']==pitchid];yaws=[d for d in geo.values() if d['parent']==yawid];fixed=[geo[n] for n in owned if geo[n]['parent'] not in [pitchid,yawid]]
allowed=[]
for s in [-1,1]:
 for a in ['trunnion','axle_cap']:
  allowed.append(('B14.laser.yoke_trim.'+str(s),'B14.laser.'+a+'.'+str(s)))
poses=[];allverts=[]
for yd in [-25,-12.5,0,12.5,25]:
 for pd in [0,5,10,15,20]:
  dy=Y@Matrix.Rotation(math.radians(yd),4,'Z')@Y.inverted();dp=dy@Q@Matrix.Rotation(math.radians(-pd),4,'X')@Q.inverted()
  def moved(d,m):return dict(d,v=[m@p for p in d['v']])
  ms=[moved(d,dp) for d in moving];ss=[moved(d,dy) for d in yaws]+fixed;mt,mn=tree(ms);bt,bn=tree(ss);pairs=st.overlap(mt);spairs=bt.overlap(mt);pairnames=sorted(set((bn[i],mn[j]) for i,j in spairs));illegal=[p for p in pairnames if p not in allowed];allverts +=[p for d in ms for p in d['v']]
  poses.append({'yaw':yd,'elev':pd,'neighbor_pairs':len(pairs),'neighbor_objects':sorted(set(stnames[i] for i,j in pairs)),'support_pairs':pairnames,'illegal_pairs':illegal})
# Real web contacts, checked from evaluated triangles rather than build parameters.
connections=[]
for n in owned:
 if not n.startswith('B15.laser.support.'):continue
 wt,_=tree([geo[n]])
 for target in ['B14.laser.fitted_plinth','B14.laser.foundation']:
  tt,_=tree([geo[target]]);pairs=wt.overlap(tt)
  distances=[tt.find_nearest(p)[3] for p in geo[n]['v']];distances=[v for v in distances if v is not None]
  connections.append({'web':n,'target':target,'surface_intersection_pairs':len(pairs),'nearest_vertex_distance':min(distances) if distances else None,'connected_by_actual_surface_crossing':bool(pairs)})
static_support,static_support_names=tree([geo[n] for n in owned if geo[n]['parent']!=pitchid]);static_cross=st.overlap(static_support)
support_neighbor_pairs=sorted(set((stnames[i],static_support_names[j]) for i,j in static_cross))
checks={'non_target_exact':not differences,'four_web_connections':len(connections)==8 and all(c['connected_by_actual_surface_crossing'] for c in connections),'support_neighbor_clear':not support_neighbor_pairs,'original_materials':all(now['materials'].get(n)==d for n,d in source['materials'].items()),'original_worlds':now['worlds']==source['worlds'],'mounts_exact':all(v==0 for v in mountdiff.values()),'contact_all_samples_within_0_02':bool(vals) and not badcontact,'owned_manifold':all(d['nonmanifold_edges']==0 for d in topology),'owned_no_degenerate_faces':all(d['degenerate_faces']==0 for d in topology),'sampled_no_neighbor_collision':all(p['neighbor_pairs']==0 for p in poses),'sampled_no_illegal_self_collision':all(not p['illegal_pairs'] for p in poses),'object_budget':len(now['objects'])<=3600,'triangle_budget':sum(len(d['f']) for d in geo.values())<=400000}
out={'candidate':str(candidate.relative_to(ROOT)),'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'checks':checks,'passed':all(checks.values()),'non_target_checked':len(non_target),'non_target_differences':differences,'mountdiff':mountdiff,'material_differences':[{'name':n,'missing':n not in now['materials'],'expected':d,'actual':now['materials'].get(n)} for n,d in source['materials'].items() if now['materials'].get(n)!=d],'topology':topology,'web_connections':connections,'support_neighbor_pairs':support_neighbor_pairs,'contacts':{'downward_triangles':len(downfaces),'sample_count':len(samples),'min':min(vals) if vals else None,'max':max(vals) if vals else None,'failed':len(badcontact),'samples':samples},'poses':poses,'allowed_connection_pairs':allowed,'allowed_regions':'Coaxial shaft/bushing/cap annuli only, x±59.5..66, centered Y=-786/Z159.18567. Whole yoke is not exempt.','module_bounds':bbox([p for n in owned for p in geo[n]['v']]),'moving_sample_envelope':bbox(allverts),'objects':len(now['objects']),'triangles':sum(len(d['f']) for d in geo.values()),'seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'limits':['25 poses not continuous sweep','surface overlap not solid containment','22 missing R3 source objects not restored by this sample; v06 data used as context','full supply conduit not built, reserved bore/path only']}
(RUN/'data'/('check_'+label+'_detail.json')).write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k not in ['contacts','poses']},indent=2));print('CONTACT',out['contacts']['sample_count'],out['contacts']['min'],out['contacts']['max'],out['contacts']['failed']);print('POSE_FAILURES',[(p['yaw'],p['elev'],p['illegal_pairs']) for p in poses if p['illegal_pairs']]);assert out['passed'],'Local sample checks failed; preserve candidate and diagnostics'

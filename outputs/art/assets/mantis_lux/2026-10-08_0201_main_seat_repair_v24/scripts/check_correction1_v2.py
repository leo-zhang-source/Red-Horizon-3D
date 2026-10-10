"""Read-only actual saved candidate checks. No generation helpers, no scene mutation/save."""
from pathlib import Path
import bpy,bmesh,sys,json,hashlib,math,time,resource
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from scene_records import snapshot
from check_geometry_math_v2 import *
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
I=json.loads((RUN/'data/inputs.json').read_text());P=json.loads((RUN/'data/parameters_v2.json').read_text());G=P['protected_ids'];candidate=Path(bpy.data.filepath);T=time.monotonic();mutable=sum(G.values(),[])
def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();d={'name':o.name,'parent':o.parent.name if o.parent else None,'v':[e.matrix_world@v.co for v in m.vertices],'f':[tuple(t.vertices) for t in m.loop_triangles]};e.to_mesh_clear();return d
def tree(ds):
 v=[];f=[];names=[];faces=[]
 for d in ds:
  off=len(v);v+=d['v'];f +=[tuple(off+i for i in t) for t in d['f']];names +=[d['name']]*len(d['f']);faces +=[[d['v'][i] for i in t] for t in d['f']]
 return BVHTree.FromPolygons(v,f,all_triangles=True),names,faces
def bounds(d):return [[min(p[i] for p in d['v']) for i in range(3)],[max(p[i] for p in d['v']) for i in range(3)]]
def raw(o):return {'vertices':[list(v.co) for v in o.data.vertices],'edges':[list(e.vertices) for e in o.data.edges],'faces':[(list(p.vertices),p.material_index) for p in o.data.polygons],'slots':[m.name if m else None for m in o.data.materials],'modifier_count':len(o.modifiers)}
now=snapshot();geo={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH'};matrices={o.name:o.matrix_world.copy() for o in bpy.data.objects};members={o.name:sorted(c.name for c in o.users_collection) for o in bpy.data.objects};optics={n:raw(bpy.data.objects[n]) for n in G['rigid_body_only']};owned=[n for n in G['editable_support'] if n in geo];topology=[]
for n in owned:
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();bm=bmesh.new();bm.from_mesh(m);topology.append({'name':n,'nonmanifold':sum(not ed.is_manifold for ed in bm.edges),'degenerate_faces':sum(f.calc_area()<1e-7 for f in bm.faces),'bad_edge_examples':[[list(o.matrix_world@v.co) for v in ed.verts] for ed in bm.edges if not ed.is_manifold][:20]});bm.free();e.to_mesh_clear()
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['candidate']['path']));source=snapshot();source_mats={o.name:o.matrix_world.copy() for o in bpy.data.objects};source_members={o.name:sorted(c.name for c in o.users_collection) for o in bpy.data.objects};oldoptics={n:raw(bpy.data.objects[n]) for n in G['rigid_body_only']}
non=[n for n in source['objects'] if n not in mutable];non_diff=[n for n in non if now['objects'].get(n)!=source['objects'][n] or members.get(n)!=source_members[n]]
rigid_error=max(abs((matrices[n]@source_mats[n].inverted())[i][j]-(Matrix.Translation((0,0,-6)))[i][j]) for n in G['rigid_body_only'] for i in range(4) for j in range(4))
root_checks={n:{'parent':now['objects'][n]['parent']==source['objects'][n]['parent'],'scale':max(abs(matrices[n].to_scale()[i]-source_mats[n].to_scale()[i]) for i in range(3)),'world_position_error':(matrices[n].translation-Vector(P['roots'][n.rsplit('.',1)[1]])).length} for n in G['interface_roots']}
bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['v06']['path']));mountdiff={n:max(abs(matrices[n][i][j]-bpy.data.objects[n].matrix_world[i][j]) for i in range(4) for j in range(4)) for n in ['laser.mount','weapon.0.mount','weapon.1.mount']};roofgeo=[geom(bpy.data.objects[n]) for n in ['hull.upper','ext.repair_skin.upper']];restored=[geom(o) for o in bpy.data.objects if o.type=='MESH' and (o.name.startswith('ext.rcs.') or o.name.startswith('ext.repair_skin.'))];roof,_,_=tree(roofgeo)
# Complete affine-domain bottom proof against actual live v06 triangles, not saved plan cells.
pad=geo['B14.laser.fitted_plinth'];pb=bounds(pad);domainbb=(pb[0][0],pb[1][0],pb[0][1],pb[1][1]);source_tris=[]
for d in roofgeo:
 for fi,ids in enumerate(d['f']):
  vs=[d['v'][i] for i in ids];pl=plane(vs)
  if pl:
   poly=ccw([[v.x,v.y] for v in vs]);bb=xy_bounds(poly)
   if overlap_bounds(bb,domainbb):source_tris.append((d['name'],fi,poly,bb,pl))
contacts=[];totalarea=0.;missingarea=0.;penetration=[];maxgap=-1e30;mingap=1e30
max_source_coord=max(abs(v) for name,fi,poly,bb,pl in source_tris for q in poly for v in [q[0],q[1],evalplane(pl,*q)])
# Four float32 coordinate ULPs, explicitly distinct from .02m bearing tolerance.
penetration_precision=4*2**(math.floor(math.log2(max_source_coord))-23)
assert penetration_precision<=.001, 'Unexpected source scale requires explicit precision review'
minimum_all_source_gap=1e30
for fi,ids in enumerate(pad['f']):
 vs=[pad['v'][i] for i in ids]
 if (vs[1]-vs[0]).cross(vs[2]-vs[0]).z>=-1e-8:continue
 poly=ccw([[v.x,v.y] for v in vs]);bb=xy_bounds(poly);pl=plane(vs);remain=[poly];valid=[];high=[]
 for name,si,sp,sb,spl in source_tris:
  if not overlap_bounds(bb,sb):continue
  inter=clip2(poly,sp)
  if not inter:continue
  gaps=[evalplane(pl,*q)-evalplane(spl,*q) for q in inter]
  minimum_all_source_gap=min(minimum_all_source_gap,min(gaps))
  if min(gaps)<-penetration_precision:high.append({'source':[name,si],'min_gap':min(gaps)})
  if min(gaps)>=-penetration_precision and max(gaps)<=.02:
   valid.append([name,si]);maxgap=max(maxgap,max(gaps));mingap=min(mingap,min(gaps));remain=[piece for rem in remain for piece in subtract2(rem,sp)]
 miss=sum(area2(p) for p in remain);missingarea+=miss;totalarea+=area2(poly)
 if high:penetration.append({'face':fi,'higher_source':high})
 contacts.append({'face':fi,'projected_area':area2(poly),'uncovered_area':miss,'matched_sources':valid})
# Actual broad interface areas, not mere intersection counts.
interfaces=[]
for a,b,z,expected in [('B14.laser.fitted_plinth','B14.laser.foundation',75.3,64/2*math.sin(math.tau/64)*(22**2-9**2)),('B14.laser.foundation','B14.laser.bearing',77.3,1000.5589684841547),('B14.laser.bearing','B21.laser.support.yaw_bridge',79.5,1000.5589684841547)]+[('B21.laser.support.yaw_bridge','B14.laser.yoke.'+str(s),87,148.917617974) for s in [-1,1]]:
 c=horizontal_contact(geo[a],geo[b],z);c.update(from_id=a,to_id=b,expected_area=expected,relative_error=abs(c['actual_area_m2']-expected)/expected);interfaces.append(c)
# Closed section contours measured from actual triangles.
def section(d,axis,value):
 other=[i for i in range(3) if i!=axis];edges=set();coord={}
 for f in d['f']:
  pts=[d['v'][i] for i in f];hits=[]
  for a,b in zip(pts,pts[1:]+pts[:1]):
   if (a[axis]-value)*(b[axis]-value)<0:
    p=a+(b-a)*((value-a[axis])/(b[axis]-a[axis]));q=tuple(round(p[i],3) for i in other);coord[q]=tuple(p[i] for i in other);hits.append(q)
  if len(set(hits))==2:edges.add(tuple(sorted(set(hits))))
 adj={}
 for a,b in edges:adj.setdefault(a,set()).add(b);adj.setdefault(b,set()).add(a)
 good=bool(adj) and all(len(a)==2 for a in adj.values());loops=[];pending=set(adj)
 if good:
  while pending:
   cur=next(iter(pending));seq=[];prev=None
   while cur not in seq:seq.append(cur);pending.discard(cur);nxt=next(v for v in adj[cur] if v!=prev);prev,cur=cur,nxt
   loops.append([coord[p] for p in seq])
 return {'name':d['name'],'axis':axis,'plane':value,'closed':good,'area_m2':sum(area2(p) for p in loops),'loop_count':len(loops)}
sections=[section(pad,1,y) for y in [-817.137,-810.137,-800.137,-788.137,-776.137,-766.137]]+[section(geo['B21.laser.support.yaw_bridge'],0,.137)]+[section(geo['B14.laser.yoke.'+str(s)],2,99.137) for s in [-1,1]]
# Actual triangle AABB candidates and strict shared-boundary intersection classification.
testgeom={'v':[Vector(p) for p in [(0,0,0),(2,0,0),(0,2,0),(2,2,-1),(2,2,1),(0,-2,0)]],'f':[(0,1,2),(0,3,4),(1,0,5)]}
known_pairs=aabb_triangle_candidates(testgeom);crosspoints=intersection_points([testgeom['v'][i] for i in testgeom['f'][0]],[testgeom['v'][i] for i in testgeom['f'][1]]);edgepoints=intersection_points([testgeom['v'][i] for i in testgeom['f'][0]],[testgeom['v'][i] for i in testgeom['f'][2]])
self_method_control={'known_crossing_candidate':(0,1) in known_pairs,'shared_vertex_does_not_hide_crossing':bool(crosspoints) and not boundary_only_contact(testgeom,0,1,crosspoints),'legal_shared_edge_recognized':boundary_only_contact(testgeom,0,2,edgepoints)}
assert all(self_method_control.values()),self_method_control
self_cross=[];orientations=[];rebuilt=['B14.laser.fitted_plinth','B14.laser.foundation','B14.laser.bearing','B14.laser.bearing_inlay','B21.laser.support.yaw_bridge']
for n in owned:
 d=geo[n];pairs=aabb_triangle_candidates(d);bad=[];allowed_boundary=0
 for a,b in pairs:
  points=intersection_points([d['v'][i] for i in d['f'][a]],[d['v'][i] for i in d['f'][b]])
  if not points:continue
  if boundary_only_contact(d,a,b,points):allowed_boundary+=1
  else:bad.append([a,b])
 self_cross.append({'name':n,'candidate_method':'independent triangle AABB spatial hash5m','candidate_count':len(pairs),'legal_boundary_contacts':allowed_boundary,'nonadjacent_triangle_intersections':bad[:30],'count':len(bad)})
 orientations.append(dict(name=n,rebuilt=n in rebuilt,**mesh_orientation_volume(d)))
# Full scene contexts: all candidate non-target meshes plus restored v06 objects.
external=[d for n,d in geo.items() if n not in mutable]+restored;ext,extn,extf=tree(external)
Q=matrices['B14.laser.pitch'];Y=matrices['B14.laser.yaw'];pitch=[d for d in geo.values() if d['parent']=='B14.laser.pitch'];yaw=[d for d in geo.values() if d['parent']=='B14.laser.yaw'];fixed=[geo[n] for n in owned if geo[n]['parent'] not in ['B14.laser.pitch','B14.laser.yaw']];ft,fn,ff=tree(fixed)
def moved(ds,M):return [dict(d,v=[M@v for v in d['v']]) for d in ds]
def illegal_contacts(treeA,nA,fA,treeB,nB,fB,allow):
 pairs=treeA.overlap(treeB);bad=[];accepted=0
 for a,b in pairs:
  pts=intersection_points(fA[a],fB[b])
  if not pts:continue
  if allow(nA[a],nB[b],pts):accepted+=1
  else:bad.append({'objects':[nA[a],nB[b]],'points':[list(p) for p in pts[:3]]})
 return {'bvh_pairs':len(pairs),'allowed_actual_pairs':accepted,'illegal_count':len(bad),'illegal_examples':bad[:12]}
def ring_allowed(a,b,pts):
 return a in ['B14.laser.bearing','B14.laser.bearing_inlay'] and b=='B21.laser.support.yaw_bridge' and all(abs(p.z-79.5)<.02 and 8.98<=math.hypot(p.x,p.y+788)<=20.02 for p in pts)
def shaft_allowed(a,b,pts):
 for s in [-1,1]:
  if a=='B14.laser.yoke_trim.'+str(s) and b in ['B14.laser.trunnion.'+str(s),'B14.laser.axle_cap.'+str(s)]:
   return all(59.48<=abs(p.x)<=66.02 and math.hypot(p.y+736,p.z-130)<=18.02 for p in pts)
 return False
yawposes=[];pitchposes=[];angles=sorted(set(range(-25,26,5))|{-12.5,12.5});noallow=lambda a,b,p:False
for yd in angles:
 dy=Y@Matrix.Rotation(math.radians(yd),4,'Z')@Y.inverted();ys=moved(yaw,dy);yt,yn,yf=tree(ys)
 yext=illegal_contacts(ext,extn,extf,yt,yn,yf,noallow);yself=illegal_contacts(ft,fn,ff,yt,yn,yf,ring_allowed);yawposes.append({'yaw':yd,'external':yext,'stationary_supports':yself})
 support,ns,fs=tree(ys+fixed)
 for pd in [0,2.5,5,7.5,10,12.5,15,17.5,20]:
  dp=dy@Q@Matrix.Rotation(math.radians(-pd),4,'X')@Q.inverted();ms=moved(pitch,dp);mt,mn,mf=tree(ms);outside=illegal_contacts(ext,extn,extf,mt,mn,mf,noallow)
  # Mechanical shaft region follows yaw; test in neutral-yaw coordinates.
  inv=dy.inverted();allow=lambda a,b,pts:shaft_allowed(a,b,[inv@p for p in pts]);own=illegal_contacts(support,ns,fs,mt,mn,mf,allow);pitchposes.append({'yaw':yd,'pitch':pd,'external':outside,'own_supports':own})
# Neutral saved support versus all external surfaces.
ot,on,of=tree([geo[n] for n in owned]);static_ext=illegal_contacts(ext,extn,extf,ot,on,of,noallow)
# Preserved shaft/body seating along actual optical-hull axis; meaningful overlap length.
hull,_,_=tree([geo['B14.laser.optical_hull']]);shaft_body=[]
for s in [-1,1]:
 hit=hull.ray_cast(Vector((0,-736,130)),Vector((s,0,0)),100)[0];g=geo['B14.laser.trunnion.'+str(s)];inner=min(abs(v.x) for v in g['v']);outer=max(abs(v.x) for v in g['v']);shaft_body.append({'side':s,'hull_exit':list(hit) if hit else None,'shaft_inner_abs_x':inner,'shaft_outer_abs_x':outer,'body_embed_length':abs(hit.x)-inner if hit else None})
# Decorative inset: bounded material interface only, with explicit coplanar-risk evidence.
be,bn,bf=tree([geo['B14.laser.bearing']]);it,ins,inf=tree([geo['B14.laser.bearing_inlay']]);inset_points=[];coplanar_top=0.;coplanar_outer=0.
for ia,ib in be.overlap(it):
 a,b=bf[ia],inf[ib];pts=intersection_points(a,b);inset_points+=pts;na=(a[1]-a[0]).cross(a[2]-a[0]);nb=(b[1]-b[0]).cross(b[2]-b[0]);na.normalize();nb.normalize()
 if abs(abs(na.dot(nb))-1)<1e-7 and abs(na.dot(b[0]-a[0]))<2e-4:
  ax=max(range(3),key=lambda i:abs(na[i]));ds=[i for i in range(3) if i!=ax];inter=clip2(ccw([[v[i] for i in ds] for v in a]),ccw([[v[i] for i in ds] for v in b]))
  if inter:
   value=area2(inter)/abs(na[ax])
   if abs(na.z)>.9:coplanar_top+=value
   else:coplanar_outer+=value
inset={'bounded':all(17.98<=math.hypot(v.x,v.y+788)<=20.02 and 79.28<=v.z<=79.52 for v in inset_points),'actual_points':len(inset_points),'coplanar_top_area_m2':coplanar_top,'coplanar_outer_area_m2':coplanar_outer,'visual_risk':'Co-located exterior material surfaces can flicker; quantify and disclose, not blanket-exempt or declare visual pass'}
axis_error=max(abs(matrices[n].to_3x3()[i][j]-(1 if i==j else 0)) for n in G['interface_roots'] for i in range(3) for j in range(3))
expected_area=json.loads((RUN/'data/vertical_axis_candidate_v2.json').read_text())['fixed_seat']['area_m2']
checks={'world_Z_axes_unchanged':axis_error<1e-6,'actual_footprint_area_matches_spec':abs(totalarea-expected_area)<.01,'rebuilt_mesh_orientation_volume':all(v['orientation_or_edge_incidence_failures']==0 and not v['duplicate_triangles'] and not v['degenerate_triangles'] and v['signed_volume_m3']>1e-6 for v in orientations if v['rebuilt']),'decorative_contact_confined_to_spec':inset['bounded'],'non_target1913_exact':len(non)==1913 and not non_diff,'removed_only_authorized':set(source['objects'])-set(now['objects'])==set(P['removed_ids']),'no_new_objects':not(set(now['objects'])-set(source['objects'])),'optical_local_exact':optics==oldoptics,'optical_modifiers_zero':all(v['modifier_count']==0 for v in optics.values()),'optical_common_translation':rigid_error<1e-5,'roots_protected_and_at_spec':all(v['parent'] and v['scale']<1e-5 and v['world_position_error']<1e-5 for v in root_checks.values()),'mounts_original':all(v<=1e-5 for v in mountdiff.values()),'original_materials':all(now['materials'].get(n)==v for n,v in source['materials'].items()),'original_worlds':now['worlds']==source['worlds'],'all_bearing_face_domains':bool(contacts) and missingarea<1e-4 and not penetration and mingap>=-penetration_precision and maxgap<=.02,'actual_interface_areas':all(v['relative_error']<=.01 for v in interfaces),'closed_sections':all(v['closed'] and v['area_m2']>1 for v in sections),'support_manifold':all(v['nonmanifold']==0 for v in topology),'support_non_degenerate':all(v['degenerate_faces']==0 for v in topology),'no_support_self_intersections':all(v['count']==0 for v in self_cross),'all_yaw_external_and_fixed':all(p['external']['illegal_count']==0 and p['stationary_supports']['illegal_count']==0 for p in yawposes),'all_pitch_external_and_own':all(p['external']['illegal_count']==0 and p['own_supports']['illegal_count']==0 for p in pitchposes),'static_external_clear':static_ext['illegal_count']==0,'shaft_body_connection':all(v['body_embed_length'] is not None and v['body_embed_length']>0 for v in shaft_body),'object_budget':len(now['objects'])<=3600,'triangle_budget':sum(len(d['f']) for d in geo.values())<=400000}
out={'candidate':str(candidate.relative_to(ROOT)),'sha256':hashlib.sha256(candidate.read_bytes()).hexdigest(),'checks':checks,'passed':all(checks.values()),'non_target_count':len(non),'non_target_differences':non_diff,'rigid_error':rigid_error,'roots':root_checks,'mount_differences':mountdiff,'contact_domain':{'actual_downward_triangles':len(contacts),'actual_projected_area':totalarea,'uncovered_area':missingarea,'min_gap':mingap,'max_gap':maxgap,'penetration_precision_m':penetration_precision,'max_source_coord':max_source_coord,'minimum_all_source_gap':minimum_all_source_gap,'expected_area':expected_area,'higher_source_violations':penetration,'per_face':contacts},'interfaces':interfaces,'decorative_inset':inset,'sections':sections,'topology':topology,'support_self_intersection':self_cross,'mesh_orientation_volume':orientations,'axis_orientation_error':axis_error,'self_intersection_control':self_method_control,'yaw_poses':yawposes,'pitch_poses':pitchposes,'static_external':static_ext,'shaft_body':shaft_body,'whole_scene_context_mesh_count':len(external),'objects':len(now['objects']),'triangles':sum(len(d['f']) for d in geo.values()),'seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'limits':['117 pitch/yaw poses and13 full yaw positions are discrete, not continuous swept volume','triangle surface intersection tested; full closed-solid containment not independently proved','shaft/hull axis seating is sampled mechanical evidence, not structural stress certification','supply reserved bores only, no completed conduit','source context fully included; no ROI restriction in final collision check','C independent reopening pending; author program result is not C or visual approval']}
(RUN/'data/check_correction1_v2.json').write_text(json.dumps(out,indent=2));print(json.dumps({'checks':checks,'contacts':{k:v for k,v in out['contact_domain'].items() if k!='per_face'},'interfaces':interfaces,'sections':sections,'topology':topology,'self_cross':self_cross,'orientation_volume':orientations,'decorative_inset':inset,'shaft_body':shaft_body,'seconds':out['seconds'],'rss_bytes':out['rss_bytes']},indent=2));assert out['passed'],'Correction1 actual verification failed; preserve evidence, no automatic repair'

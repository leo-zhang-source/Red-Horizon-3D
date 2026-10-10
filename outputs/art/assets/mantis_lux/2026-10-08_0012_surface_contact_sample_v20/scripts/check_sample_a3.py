"""Independent author check: actual reopened candidate, then actual R3/v06; no saves."""
import sys,json,time,resource,hashlib,math
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene_records import *
import bmesh
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
T=time.monotonic();I=json.loads((RUN/'data/inputs.json').read_text());REL=I['release'];PAR=json.loads((RUN/'data/parameters.json').read_text());BASE=ROOT/I['source_inputs']['baseline']['path'];R3=ROOT/next(x['path'] for x in I['source_inputs']['candidate_inventory'] if x['path'].endswith('r3.blend'));CAND=Path(bpy.data.filepath);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();hashes={str(p.relative_to(ROOT)):sha(p) for p in [BASE,R3,CAND]};EDIT=REL['editable_geometry_ids'];RESTORE=REL['restore_unchanged_ids'];PROTECT=json.loads((ROOT/'outputs/knowledge/blender_workflow/2026-10-07_2341_p_module_plan_v01/data/module_ownership.json').read_text())
def geom(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[list(o.matrix_world@x.co) for x in m.vertices];f=[list(x.vertices) for x in m.loop_triangles];bm=bmesh.new();bm.from_mesh(m);tp={'boundary':sum(e.is_boundary for e in bm.edges),'nonmanifold':sum(not e.is_manifold for e in bm.edges),'degenerate':sum(f.calc_area()<1e-7 for f in bm.faces)};bm.free();e.to_mesh_clear();return {'v':v,'f':f,'topology':tp,'aabb':[[min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)]]}
def tree(gg):
 vs=[];fs=[];names=[]
 for n,g in gg.items():
  k=len(vs);vs.extend(g['v']);fs.extend(tuple(k+i for i in f) for f in g['f']);names.extend([n]*len(g['f']))
 return BVHTree.FromPolygons(vs,fs,all_triangles=True),names
bpy.context.view_layer.update();cand=snapshot();cg={o.name:geom(o) for o in bpy.data.objects if o.type=='MESH'};rawbase={n:[list(bpy.data.objects[n].matrix_world@v.co) for v in bpy.data.objects[n].data.vertices] for n in EDIT};candidate_deps={'external_images':[{'name':im.name,'path':im.filepath,'packed':bool(im.packed_file)} for im in bpy.data.images if im.source=='FILE'],'linked_libraries':[l.filepath for l in bpy.data.libraries]};tri_total=sum(len(g['f']) for g in cg.values())
bpy.ops.wm.open_mainfile(filepath=str(R3));bpy.context.view_layer.update();old=snapshot();oldedit={n:geom(bpy.data.objects[n]) for n in EDIT}
bpy.ops.wm.open_mainfile(filepath=str(BASE));bpy.context.view_layer.update();source=snapshot();sg={n:geom(bpy.data.objects[n]) for n in ['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower']};upper,uppernames=tree({n:g for n,g in sg.items() if 'upper' in n})
# Protection list format follows published plan, not builder snapshot.
protect=PROTECT.get('protected_ids',PROTECT.get('protected',[]));protect=[x['name'] if isinstance(x,dict) else x for x in protect]
assert len(protect)==1672,len(protect)
checks={};details={}
checks['source_hashes_unchanged']=hashes=={str(p.relative_to(ROOT)):sha(p) for p in [BASE,R3,CAND]}
missing=[n for n in protect if n not in cand['objects']];changed=[n for n in protect if n in cand['objects'] and cand['objects'][n]!=source['objects'][n]];checks['1672_source_objects']=not missing and not changed;details['protected']={'expected':len(protect),'missing':missing,'changed':changed}
non=[n for n in old['objects'] if n not in EDIT];delta=[n for n in non if cand['objects'].get(n)!=old['objects'][n]];checks['all_nontarget_R3_objects_unchanged']=not delta;details['nontarget']={'count':len(non),'changed':delta};checks['only22_added']=set(cand['objects'])-set(old['objects'])==set(RESTORE);checks['materials_unchanged']=cand['materials']==old['materials'];details['material_delta']={'missing':sorted(set(old['materials'])-set(cand['materials'])),'extra':sorted(set(cand['materials'])-set(old['materials'])),'changed':[n for n in old['materials'] if n in cand['materials'] and old['materials'][n]!=cand['materials'][n]]};checks['worlds_unchanged']=cand['worlds']==old['worlds'];checks['scene_budget']=len(cand['objects'])<=3600 and tri_total<=400000
# Independent lower-surface identification: compare actual evaluated positions to raw bearing sheet.
contact={}
for n in EDIT:
 g=cg[n];vs=[Vector(p) for p in g['v']];raw=rawbase[n];N=len(raw);matched=set()
 source_tri=[]
 for sn,gg in sg.items():
  if 'upper' not in sn:continue
  for f in gg['f']:
   aa,bb,cc=[gg['v'][j] for j in f];den=(bb[0]-aa[0])*(cc[1]-aa[1])-(bb[1]-aa[1])*(cc[0]-aa[0])
   if abs(den)<1e-8:continue
   lo=[min(q[j] for q in [aa,bb,cc]) for j in range(2)];hi=[max(q[j] for q in [aa,bb,cc]) for j in range(2)]
   if any(hi[j]<g['aabb'][0][j] or lo[j]>g['aabb'][1][j] for j in range(2)):continue
   source_tri.append((aa,bb,cc,den,lo,hi))
 def algebraic_top(p):
  hits=[];x,y=p.x,p.y
  for aa,bb,cc,den,lo,hi in source_tri:
   if not(lo[0]-1e-5<=x<=hi[0]+1e-5 and lo[1]-1e-5<=y<=hi[1]+1e-5):continue
   u=((x-aa[0])*(cc[1]-aa[1])-(y-aa[1])*(cc[0]-aa[0]))/den;v=((bb[0]-aa[0])*(y-aa[1])-(bb[1]-aa[1])*(x-aa[0]))/den
   if u>=-1e-8 and v>=-1e-8 and u+v<=1+1e-8:hits.append(aa[2]+u*(bb[2]-aa[2])+v*(cc[2]-aa[2]))
  return max(hits) if hits else None

 for i,p in enumerate(raw):
  eligible=[j for j in [i,i+N] if j<len(vs) and (vs[j]-Vector(p)).length<.00001]
  assert eligible,('No unchanged actual bearing vertex',n,i)
  matched.update(eligible)
 rows=[];bearing_tri=[];area=0;projected_edges={}
 for fi,f in enumerate(g['f']):
  if not all(i in matched for i in f):continue
  a,b,c=[vs[i] for i in f];normal=(b-a).cross(c-a);bearing_tri.append(fi);area+=abs(normal.z)*.5
  for aa,bb in zip(f,f[1:]+f[:1]):projected_edges.setdefault(tuple(sorted((aa,bb))),0);projected_edges[tuple(sorted((aa,bb)))]+=1
  for u in range(9):
   for v in range(9-u):
    p=a*(1-(u+v)/8)+b*(u/8)+c*(v/8);near,nn,idx,dist=upper.find_nearest(p);h,hn,hidx,rd=upper.ray_cast(Vector((p.x,p.y,2000)),Vector((0,0,-1)),4000)
    az=algebraic_top(p) if u>0 and v>0 and u+v<8 and abs(normal.z)>1e-7 else None
    rows.append({'algebraic_top_gap':p.z-az if az is not None else None,'triangle':fi,'point':list(p),'source_object':uppernames[idx] if idx is not None else None,'source_combined_triangle':idx,'source_nearest':list(near) if near is not None else None,'signed_nearest_normal_gap':(p-near).dot(nn) if near is not None else None,'distance':dist,'highest_ray_z_gap':p.z-h.z if h is not None else None,'boundary_sample':u==0 or v==0 or u+v==8,'vertical_riser':abs(normal.z)<1e-7})
 agaps=[r['algebraic_top_gap'] for r in rows if r['algebraic_top_gap'] is not None];checks[n+'_interior_is_upper_envelope']=bool(agaps) and max(abs(g) for g in agaps)<=.02
 valid=[r['distance'] for r in rows if r['distance'] is not None];poly=PAR[n];expected=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1])))*.5;top=g['topology'];checks[n+'_closed_nondegenerate']=all(v==0 for v in top.values());checks[n+'_full_bearing']=len(valid)==len(rows) and bool(valid) and max(valid)<=.02;checks[n+'_footprint_area']=abs(area-expected)<.1
 def edge_dist(p,a,b):
  a=Vector(a);b=Vector(b);p=Vector(p);t=max(0,min(1,(p-a).dot(b-a)/(b-a).length_squared));return (p-(a+(b-a)*t)).length
 boundary={i for e,num in projected_edges.items() if num==1 for i in e};max_boundary=max(min(edge_dist(vs[i][:2],a,b) for a,b in zip(poly,poly[1:]+poly[:1])) for i in boundary);checks[n+'_boundary_preserved']=max_boundary<.002
 gaps=[r['highest_ray_z_gap'] for r in rows if r['highest_ray_z_gap'] is not None];contact[n]={'bearing_triangle_indices':bearing_tri,'evaluated_bearing_vertices':len(matched),'sample_count':len(rows),'missing':len(rows)-len(valid),'algebraic_interior_gap_range':[min(agaps),max(agaps)] if agaps else None,'nearest_distance_max':max(valid) if valid else None,'over_002':sum(x>.02 for x in valid),'highest_ray_z_gap_range':[min(gaps),max(gaps)] if gaps else None,'projected_area':area,'expected_area':expected,'max_boundary_distance':max_boundary,'topology':top,'aabb':g['aabb'],'samples':rows}
# Existing 3580 tested aperture origins: exact frozen grid regeneration from fixed lip inner boundary.
obst,owner=tree(cg);ap=[]
for side in [-1,1]:
 g=cg['B14.drive.lip.'+str(side)];front=min(p[1] for p in g['v']);pts=sorted(set((round(p[0],5),round(p[2],5)) for p in g['v'] if abs(p[1]-front)<.0002));outer={pts[i] for i in convex_hull_2d([Vector(p) for p in pts])};ip=[p for p in pts if p not in outer];inner=[ip[i] for i in convex_hull_2d([Vector(p) for p in ip])]
 if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(inner,inner[1:]+inner[:1]))<0:inner.reverse()
 x0,x1=min(p[0] for p in inner),max(p[0] for p in inner);z0,z1=min(p[1] for p in inner),max(p[1] for p in inner);coords=[]
 for ix in range(math.ceil((x1-x0)/2)+1):
  x=x0+(x1-x0)*ix/math.ceil((x1-x0)/2)
  for iz in range(math.ceil((z1-z0)/2)+1):
   z=z0+(z1-z0)*iz/math.ceil((z1-z0)/2)
   if all((b[0]-a[0])*(z-a[1])-(b[1]-a[1])*(x-a[0])>=-1e-4 for a,b in zip(inner,inner[1:]+inner[:1])):coords.append((x,z))
 for a,b in zip(inner,inner[1:]+inner[:1]):
  for j in range(21):coords.append((a[0]+(b[0]-a[0])*j/20,a[1]+(b[1]-a[1])*j/20))
 hits=[]
 for x,z in coords:
  p,nn,idx,dist=obst.ray_cast(Vector((x,front-.005,z)),Vector((0,-1,0)),500)
  if p is not None:hits.append({'origin':[x,front-.005,z],'object':owner[idx],'hit':list(p)})
 ap.append({'side':side,'count':len(coords),'hits':hits})
checks['3580_aperture_rays_clear']=sum(a['count'] for a in ap)==3580 and all(not a['hits'] for a in ap)
# Triangle intersection checks with actual entry geometry, never just point/AABB approval.
entry={n:g for n,g in cg.items() if n.startswith('ext.entry.') or n.startswith('entry.') or 'walkway' in n or 'corridor' in n};et,_=tree(entry);entry_hits={n:len(tree({n:cg[n]})[0].overlap(et)) for n in EDIT};checks['no_new_entry_triangle_intrusion']=all(v==0 for v in entry_hits.values())
# Since every bearing face is above source upper shell and top thickness points outward, the new solids cannot penetrate protected interior beneath it when full-bearing succeeds.
checks['candidate_has_no_linked_library']=not candidate_deps['linked_libraries'];details.update(scene={'objects':len(cand['objects']),'triangles':tri_total},aperture=ap,entry={'tested_objects':sorted(entry),'triangle_hits':entry_hits},dependencies=candidate_deps)
(RUN/'data/contact_a3.json').write_text(json.dumps(contact,indent=2));report={'candidate':str(CAND.relative_to(ROOT)),'sha256':sha(CAND),'checks':checks,'passed':all(checks.values()),'details':details,'contact_summary':{n:{k:v for k,v in c.items() if k!='samples'} for n,c in contact.items()},'source_hashes':hashes,'performance':{'seconds':time.monotonic()-T,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},'limitations':['B author check, C independent pending','Unchanged left root/shoulder/fins/spines retain known failures','Triangle entry check plus upper-shell bearing applies to these two plates only']};(RUN/'data/check_a3.json').write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k not in ['details','contact_summary']},indent=2));assert report['passed'],'Sample check failed; retain evidence'

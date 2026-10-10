"""P06 initial single-carrier construction, only target mesh replaced."""
import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from numeric_utils import *
from mathutils.geometry import delaunay_2d_cdt
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
T=time.monotonic();I=json.loads((RUN/'data/inputs.json').read_text());P=json.loads((RUN/'data/parameters.json').read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for r in I.values():assert sha(ROOT/r['path'])==r['sha256'],r['path']
source=ROOT/I['candidate']['path'];bpy.ops.wm.open_mainfile(filepath=str(source));before=scene_snapshot();target=bpy.data.objects[P['target']]
g=geometry(bpy.data.objects[P['support']]);records=tri_records(g);upper=[t for t in records if t['role']=='upper']
probe_root=(ROOT/I['source_probe_packet']['path']).parent
probe=json.loads((probe_root/'probe_result.json').read_text());assert digest(g)==probe['source_fingerprints'][P['support']]
a0=math.tau*(5+.025)/24+.01;a1=math.tau*(5+.975)/24-.01
point=lambda r,j:[r*math.cos(a0+(a1-a0)*j/8),-67.5+r*math.sin(a0+(a1-a0)*j/8)]
domain=ccw([point(152,j) for j in range(9)]+[point(162,j) for j in reversed(range(9))]);cells=[ccw([point(152,j),point(162,j),point(162,j+1),point(152,j+1)]) for j in range(8)]
coverage=[];relevant=set()
for k,c in enumerate(cells):
 polys=[]
 for t in upper:
  q=clip(t['xy'],c)
  if area(q)>AREA_EPS:polys.append(q);relevant.add(t['id'])
 u=union_analysis(polys,c);coverage.append({'cell':k,'domain_area':area(c),'union_area':u['union_area'],'overlaps':u['overlaps'],'holes':u['hole_intervals']})
 assert abs(u['union_area']-area(c))<AREA_EPS and not u['overlaps'] and not u['hole_intervals'],'Source prerequisite changed'
(RUN/'data/source_prerequisite_t0.json').write_text(json.dumps({'geometry_sha256':digest(g),'source':g,'relevant_triangle_ids':sorted(relevant),'coverage':coverage},indent=2))
# A single global constraint arrangement; no mesh is created before these numeric gates pass.
uv=[];inputxy=[];lookup={};inputfaces=[];sourceids=[];origin=P['cdt_local_xy_origin']
def addxy(p):
 key=tuple(p[:2])
 if key not in lookup:lookup[key]=len(uv);uv.append(Vector((p[0]-origin[0],p[1]-origin[1])));inputxy.append(list(p[:2]))
 return lookup[key]
for t in upper:
 if t['id'] not in relevant:continue
 inputfaces.append([addxy(p) for p in t['xy']]);sourceids.append(t['id'])
domain_id=len(inputfaces);inputfaces.append([addxy(p) for p in domain])
cv,ce,cf,ov,oe,of=delaunay_2d_cdt(uv,[],inputfaces,0,P['cdt_epsilon_m'],True)
# Restore exact analytic constraint coordinates before mesh creation, not by post-extrusion welding.
# CDT vectors store floating values; each event is an original input vertex or an edge intersection.
segments=[(inputxy[a],inputxy[b]) for f in inputfaces for a,b in zip(f,f[1:]+f[:1])]
def segdist(p,a,b):
 dx=b[0]-a[0];dy=b[1]-a[1];den=dx*dx+dy*dy;t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/den)) if den else 0
 return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)
worldxy=[];coordinate_evidence=[]
for j,q in enumerate(cv):
 approximate=[float(q.x)+origin[0],float(q.y)+origin[1]]
 if ov[j]:
  exact=inputxy[ov[j][0]];assert all(math.dist(exact,inputxy[k])<=1e-7 for k in ov[j]);reason={'input_vertices':ov[j]}
 else:
  nearby=[(a,b) for a,b in segments if segdist(approximate,a,b)<=1e-4];events=[]
  for ni,(a,b) in enumerate(nearby):
   for c,d in nearby[:ni]:
    ax=b[0]-a[0];ay=b[1]-a[1];bx=d[0]-c[0];by=d[1]-c[1];den=ax*by-ay*bx
    if abs(den)<1e-12:continue
    t=((c[0]-a[0])*by-(c[1]-a[1])*bx)/den;x=[a[0]+t*ax,a[1]+t*ay]
    if math.dist(x,approximate)<=1e-4 and segdist(x,a,b)<=1e-8 and segdist(x,c,d)<=1e-8:events.append(x)
  assert events,('No exact constraint event',j,approximate)
  exact=min(events,key=lambda x:math.dist(x,approximate));assert all(math.dist(x,exact)<=1e-4 for x in events)
  reason={'intersecting_segments':nearby,'event_count':len(events)}
 assert math.dist(exact,approximate)<=1e-4
 worldxy.append(list(exact));coordinate_evidence.append({'cdt_xy':approximate,'exact_constraint_xy':exact,'source':reason})
selected=[]
for f,origins in zip(cf,of):
 if domain_id not in origins:continue
 sid=[sourceids[j] for j in origins if j<domain_id]
 assert len(sid)==1,('One source triangle per cell required',origins)
 assert len(f)==3,'Triangulated cells required'
 pts=[worldxy[j] for j in f]
 if cross(*pts)<0:f=list(reversed(f));pts.reverse()
 assert area(pts)>1e-8,('Degenerate CDT cell',pts)
 selected.append({'indices':list(f),'source_triangle':sid[0],'xy':pts})
assert selected,'No source-constrained domain cells'
# Check global planar disk before extrusion and source-plane continuity at every shared vertex.
used=sorted(set(j for t in selected for j in t['indices']));remap={j:k for k,j in enumerate(used)};owners={j:[] for j in used}
for t in selected:
 for j in t['indices']:owners[j].append(t['source_triangle'])
vs=[];vertex_sources=[]
for j in used:
 xy=worldxy[j];ids=sorted(set(owners[j]));zz=[height(records[q],xy) for q in ids]
 assert max(zz)-min(zz)<=P['numeric_height_agreement_m'],('Source discontinuity',xy,ids,zz)
 for q in ids:assert contains(records[q],xy),('CDT crossed source constraint',xy,q)
 z=zz[0]+P['lower_world_z_offset'];assert z<P['top_world_z']
 vs.append([xy[0],xy[1],z]);vertex_sources.append({'source_owner':ids[0],'incident_source_triangles':ids,'source_heights':zz})
sheet=[tuple(remap[j] for j in t['indices']) for t in selected];edgeuses={}
for f in sheet:
 for a,b in zip(f,f[1:]+f[:1]):edgeuses.setdefault(tuple(sorted((a,b))),[]).append((a,b))
assert all(len(v) in [1,2] for v in edgeuses.values())
assert all(len(v)==1 or v[0]==tuple(reversed(v[1])) for v in edgeuses.values())
boundary=[v[0] for v in edgeuses.values() if len(v)==1];degree={}
for a,b in boundary:degree[a]=degree.get(a,0)+1;degree[b]=degree.get(b,0)+1
assert all(x==2 for x in degree.values())
domainarea=area(domain);sheetarea=sum(area([vs[j][:2] for j in f]) for f in sheet);assert abs(sheetarea-domainarea)/domainarea<=P['relative_area_acceptance']
arrangement=union_analysis([[vs[j][:2] for j in f] for f in sheet]);assert not arrangement['overlaps'] and abs(arrangement['union_area']-domainarea)/domainarea<=P['relative_area_acceptance']
n=len(vs);vertices=vs+[[p[0],p[1],P['top_world_z']] for p in vs];faces=[tuple(reversed(f)) for f in sheet]+[tuple(j+n for j in f) for f in sheet]+[(a,b,b+n,a+n) for a,b in boundary]
inv=target.matrix_world.inverted();materials=list(target.data.materials);assert set(p.material_index for p in target.data.polygons)=={0}
mesh=bpy.data.meshes.new('P06.carrier05.t0.mesh');mesh.from_pydata([tuple(inv@Vector(p)) for p in vertices],[],faces);mesh.update()
for m in materials:mesh.materials.append(m)
target.data=mesh;bpy.context.view_layer.update()
after=scene_snapshot();illegal=[name for name,h in before['objects'].items() if name!=P['target'] and after['objects'].get(name)!=h]
assert not illegal and set(before['objects'])==set(after['objects']),illegal
assert before['materials']==after['materials'] and before['worlds']==after['worlds']
provenance={'source_geometry_sha256':digest(g),'input_candidate':I['candidate'],'domain':domain,'cells':cells,'vertex_source_owners':vertex_sources,'coordinate_constraints':[coordinate_evidence[j] for j in used],'lower_polygons':[{'polygon':j,'vertices':list(reversed(f)),'source_triangle':selected[j]['source_triangle'],'source_polygon':records[selected[j]['source_triangle']]['polygon'],'source_xyz':records[selected[j]['source_triangle']]['xyz']} for j,f in enumerate(sheet)],'upper_polygons':list(range(len(sheet),2*len(sheet))),'side_polygons':list(range(2*len(sheet),len(faces))),'arrangement':{'vertices':len(used),'triangles':len(sheet),'boundary_edges':len(boundary),'area':sheetarea,'domain_area':domainarea,'local_origin':origin,'cdt_epsilon':P['cdt_epsilon_m']},'note':'Construction provenance must be independently checked against reopened actual triangles; no author labels exempt unexpected faces'}
(RUN/'data/provenance_t0.json').write_text(json.dumps(provenance,indent=2));(RUN/'data/source_snapshot_t0.json').write_text(json.dumps(before,indent=2))
bpy.context.preferences.filepaths.save_version=0;out=RUN/'workfiles/carrier05_t0.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out))
assert sha(source)==I['candidate']['sha256']
(RUN/'data/build_metrics_t0.json').write_text(json.dumps({'candidate_sha256':sha(out),'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'objects':len(bpy.data.objects),'changed_target':P['target'],'new_objects':0,'blender':bpy.app.version_string,'source_protection_before_save':not illegal,'arrangement':provenance['arrangement']},indent=2))
print('Saved initial single-carrier candidate; independently reopen before any acceptance')

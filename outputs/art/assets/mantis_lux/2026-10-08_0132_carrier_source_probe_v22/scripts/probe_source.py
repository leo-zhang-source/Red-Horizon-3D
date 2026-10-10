"""P03 read-only numeric source probe. No object/mesh creation, editing, rendering or save."""
import bpy, math, json, hashlib, time, resource, platform
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN=Path(__file__).resolve().parent.parent
T=time.monotonic(); AREA_EPS=1e-8; HEIGHT_EPS=1e-4; XY_EPS=1e-4; BARY_EPS=1e-8
I=json.loads((RUN/'data/inputs.json').read_text())
hash_file=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for ref in I.values(): assert hash_file(ROOT/ref['path'])==ref['sha256'],ref['path']
source=ROOT/I['candidate']['path']; before_hash=hash_file(source)
bpy.ops.wm.open_mainfile(filepath=str(source))
def digest(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def geometry(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
 d={'object':o.name,'vertices':[list(e.matrix_world@v.co) for v in m.vertices],'polygons':[list(p.vertices) for p in m.polygons],'triangles':[{'id':j,'polygon':t.polygon_index,'v':list(t.vertices)} for j,t in enumerate(m.loop_triangles)]}
 e.to_mesh_clear();return d
def node_record(d):
 rec={'name':d.name,'use_nodes':d.use_nodes,'nodes':[],'links':[]}
 if hasattr(d,'diffuse_color'):rec['diffuse_color']=list(d.diffuse_color)
 if d.use_nodes:
  for n in d.node_tree.nodes:
   vals=[]
   for x in n.inputs:
    if hasattr(x,'default_value'):
     val=x.default_value
     try:val=list(val)
     except TypeError:pass
     vals.append([x.name,val if isinstance(val,(str,int,float,bool,list,type(None))) else str(val)])
   rec['nodes'].append([n.name,n.bl_idname,vals])
  rec['links']=[(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in d.node_tree.links]
 return rec
def scene_snapshot():
 objects={}
 for o in bpy.data.objects:
  d={'type':o.type,'world':[list(r) for r in o.matrix_world],'basis':[list(r) for r in o.matrix_basis],'parent':o.parent.name if o.parent else None,'visibility':[o.hide_render,o.hide_viewport,o.hide_get()],'props':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in o.data.materials] if hasattr(o.data,'materials') else []}
  if o.type=='MESH':d['geometry']=digest(geometry(o))
  elif o.type=='LIGHT':d['light']=[o.data.type,o.data.energy,list(o.data.color)]
  elif o.type=='CAMERA':d['camera']=[o.data.type,o.data.lens,o.data.ortho_scale,o.data.clip_start,o.data.clip_end]
  objects[o.name]=digest(d)
 return {'objects':objects,'materials':{m.name:digest(node_record(m)) for m in bpy.data.materials},'worlds':{m.name:digest(node_record(m)) for m in bpy.data.worlds},'datablock_counts':{n:len(getattr(bpy.data,n)) for n in ['objects','meshes','materials','worlds','cameras','lights','collections','scenes']}}
before=scene_snapshot()
names=['B14.core.base.05','B16.core.contact.carrier.05','B16.core.band_backing.05']
G={n:geometry(bpy.data.objects[n]) for n in names}
def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def area(p):return abs(sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))/2) if len(p)>=3 else 0
def ccw(p):return p if sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))>=0 else list(reversed(p))
def clip(p,bound):
 p=list(p)
 for a,b in zip(bound,bound[1:]+bound[:1]):
  old=p;p=[]
  if not old:break
  for s,e in zip(old,old[1:]+old[:1]):
   ds=cross(a,b,s);de=cross(a,b,e);si=ds>=-1e-10;ei=de>=-1e-10
   if si!=ei:
    t=ds/(ds-de);p.append([s[j]+t*(e[j]-s[j]) for j in range(2)])
   if ei:p.append(e)
 return p
def tri_records(g):
 out=[]
 for t in g['triangles']:
  p=[g['vertices'][j] for j in t['v']];n=(Vector(p[1])-Vector(p[0])).cross(Vector(p[2])-Vector(p[0]));norm=n.normalized() if n.length else n
  out.append(dict(t,xyz=p,xy=ccw([v[:2] for v in p]),normal=list(norm),normal_z=norm.z,slope_degrees=math.degrees(math.acos(min(1,abs(norm.z)))) if n.length else None,role='upper' if n.z>1e-8 else 'lower' if n.z < -1e-8 else 'vertical',area3d=n.length/2))
 return out
R={n:tri_records(g) for n,g in G.items()};base=R[names[0]];upper=[t for t in base if t['role']=='upper']
def height(t,p):
 a,b,c=t['xyz'];den=cross(a,b,c)
 if abs(den)<1e-12:return None
 u=cross(p,b,c)/den;v=cross(a,p,c)/den;w=1-u-v
 return u*a[2]+v*b[2]+w*c[2]
def contains(t,p):
 a,b,c=t['xyz'];den=cross(a,b,c)
 if abs(den)<1e-12:return False
 u=cross(p,b,c)/den;v=cross(a,p,c)/den;return min(u,v,1-u-v)>=-BARY_EPS
a0=math.tau*5.025/24+.01;a1=math.tau*5.975/24-.01
pt=lambda r,a:[r*math.cos(a),-67.5+r*math.sin(a)]
cells=[ccw([pt(152,a0+(a1-a0)*j/8),pt(162,a0+(a1-a0)*j/8),pt(162,a0+(a1-a0)*(j+1)/8),pt(152,a0+(a1-a0)*(j+1)/8)]) for j in range(8)]
def interval(poly,x):
 yy=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if min(a[0],b[0])-1e-10<=x<=max(a[0],b[0])+1e-10 and abs(b[0]-a[0])>1e-12:
   t=(x-a[0])/(b[0]-a[0]);yy.append(a[1]+t*(b[1]-a[1]))
 return (min(yy),max(yy)) if len(yy)>=2 else None
def merged_intervals(polys,x):
 spans=sorted(q for q in (interval(p,x) for p in polys) if q is not None);merged=[]
 for a,b in spans:
  if merged and a<=merged[-1][1]+1e-10:merged[-1][1]=max(merged[-1][1],b)
  else:merged.append([a,b])
 return merged
def union_analysis(polys,domain=None):
 xs=[v[0] for p in polys for v in p];pairs=[]
 for i,p in enumerate(polys):
  for j in range(i):
   q=clip(p,polys[j])
   if q:xs.extend(v[0] for v in q)
   ar=area(q)
   if ar>AREA_EPS:pairs.append({'a':j,'b':i,'area':ar,'polygon':q})
 if domain:xs.extend(v[0] for v in domain)
 xs=sorted(set(xs));total=0.;holes=[]
 for left,right in zip(xs,xs[1:]):
  if right-left<1e-10:continue
  lengths=[]
  for f in [.25,.75]:
   x=left+(right-left)*f;merged=merged_intervals(polys,x);lengths.append(sum(b-a for a,b in merged))
  total+=(right-left)*sum(lengths)/2
  if domain:
   x=(left+right)/2;d=interval(domain,x)
   if d:
    cursor=d[0]
    for a,b in merged_intervals(polys,x):
     if a-cursor>XY_EPS:holes.append({'slab':[left,right],'x':x,'y':[cursor,a]})
     cursor=max(cursor,b)
    if d[1]-cursor>XY_EPS:holes.append({'slab':[left,right],'x':x,'y':[cursor,d[1]]})
 return {'union_area':total,'overlaps':pairs,'hole_intervals':holes,'slabs':len(xs)-1}
coverage=[];pieces=[];overlap_records=[]
for k,cell in enumerate(cells):
 part=[]
 for t in upper:
  p=clip(t['xy'],cell)
  if area(p)>AREA_EPS:part.append({'source_triangle':t['id'],'polygon':p,'heights':[height(t,v) for v in p]})
 u=union_analysis([p['polygon'] for p in part],cell)
 for pair in u['overlaps']:
  ta=base[part[pair['a']]['source_triangle']];tb=base[part[pair['b']]['source_triangle']]
  pair.update(source_triangles=[ta['id'],tb['id']],height_differences=[height(ta,p)-height(tb,p) for p in pair['polygon']]);overlap_records.append(dict(pair,cell=k))
 coverage.append({'cell':k,'domain_area':area(cell),'piece_count':len(part),'sum_piece_area':sum(area(p['polygon']) for p in part),'union_area':u['union_area'],'uncovered_area':max(0,area(cell)-u['union_area']),'hole_intervals':u['hole_intervals'],'overlap_count':len(u['overlaps']),'slabs':u['slabs']});pieces.extend(dict(p,cell=k) for p in part)
# Independent actual upward/downward surface rays, never masked by successful algebraic samples.
def tree(g):return BVHTree.FromPolygons([Vector(v) for v in g['vertices']],[t['v'] for t in g['triangles']],all_triangles=True)
bt=tree(G[names[0]]);backtree=tree(G[names[2]]);samples=[]
for k,c in enumerate(cells):
 for i in range(9):
  for j in range(9):
   u=i/8;v=j/8;p=[(1-u)*(1-v)*c[0][d]+u*(1-v)*c[1][d]+u*v*c[2][d]+(1-u)*v*c[3][d] for d in range(2)]
   hits=[{'triangle':t['id'],'z':height(t,p)} for t in upper if contains(t,p)]
   ray,normal,index,dist=bt.ray_cast(Vector((p[0],p[1],1000)),Vector((0,0,-1)),2000)
   backing,bn,bi,bd=backtree.ray_cast(Vector((p[0],p[1],239)),Vector((0,0,1)),100)
   samples.append({'cell':k,'grid':[i,j],'xy':p,'source_hits':hits,'height_spread':max(h['z'] for h in hits)-min(h['z'] for h in hits) if hits else None,'base_ray_z':ray.z if ray is not None else None,'ray_minus_algebraic':ray.z-max(h['z'] for h in hits) if ray is not None and hits else None,'backing_first_up_z':backing.z if backing is not None else None,'backing_triangle':bi if backing is not None else None,'backing_gap_to_239':backing.z-239 if backing is not None else None})
# Full source mesh topology and continuity of shared upper edges in the inspected footprint.
edges={}
for t in base:
 for a,b in zip(t['v'],t['v'][1:]+t['v'][:1]):edges.setdefault(tuple(sorted((a,b))),[]).append({'triangle':t['id'],'directed':[a,b],'role':t['role']})
shared=[]
for e,uses in edges.items():
 ups=[x for x in uses if x['role']=='upper']
 if len(ups)<2:continue
 a,b=[G[names[0]]['vertices'][i] for i in e];fragments=[]
 for cell in cells:
  lo=0.;hi=1.
  for x,y in zip(cell,cell[1:]+cell[:1]):
   da=cross(x,y,a);db=cross(x,y,b);delta=db-da
   if abs(delta)<1e-14:
    if da < -1e-9:lo=1.;hi=0.;break
   elif delta>0:lo=max(lo,-da/delta)
   else:hi=min(hi,-da/delta)
  if hi-lo>1e-10:fragments.append([[a[i]+t*(b[i]-a[i]) for i in range(3)] for t in [lo,(lo+hi)/2,hi]])
 if not fragments:continue
 ta,tb=[base[q['triangle']] for q in ups[:2]];shared.append({'vertices':list(e),'xyz':[a,b],'source_triangles':[q['triangle'] for q in ups],'domain_fragments':fragments,'height_differences':[height(ta,p)-height(tb,p) for frag in fragments for p in frag]})
# Actual carrier footprint derives from actual upper/lower evaluated triangles; side projections are zero.
actual_polys=[t['xy'] for t in R[names[1]] if area(t['xy'])>AREA_EPS and t['role']!='vertical']
actual_union=union_analysis(actual_polys);inside=0.
for cell in cells:
 clipped=[clip(p,cell) for p in actual_polys];inside+=union_analysis([p for p in clipped if area(p)>AREA_EPS])['union_area']
domain_area=sum(area(c) for c in cells)
all_source_heights=[z for p in pieces for z in p['heights']]
back_lower=[t for t in R[names[2]] if t['role']=='lower'];back_pieces=[]
for k,c in enumerate(cells):
 for t in back_lower:
  p=clip(t['xy'],c)
  if area(p)>AREA_EPS:back_pieces.append({'cell':k,'source_triangle':t['id'],'polygon':p,'z':[height(t,v) for v in p]})
backing_coverage=[]
for k,c in enumerate(cells):
 matching=[x['polygon'] for x in back_pieces if x['cell']==k and all(abs(z-239)<=.02 for z in x['z'])]
 cover=union_analysis(matching,c)
 backing_coverage.append({'cell':k,'interface_piece_count':len(matching),'union_area':cover['union_area'],'uncovered_area':max(0,area(c)-cover['union_area']),'hole_intervals':cover['hole_intervals']})
after=scene_snapshot();after_hash=hash_file(source)
criteria={'base_source_topology':all(len(x)==2 for x in edges.values()) and all(t['area3d']>=1e-8 for t in base),'backing_interface_full_coverage':all(x['uncovered_area']<=AREA_EPS and not x['hole_intervals'] for x in backing_coverage),'source_full_coverage':all(x['uncovered_area']<=AREA_EPS and not x['hole_intervals'] for x in coverage),'no_positive_area_upper_overlap':not overlap_records,'continuous_shared_edges':all(abs(z)<=HEIGHT_EPS for x in shared for z in x['height_differences']),'algebraic_sample_coverage':all(s['source_hits'] for s in samples),'algebraic_unique_height':all(s['height_spread'] is not None and s['height_spread']<=HEIGHT_EPS for s in samples),'all_base_rays_hit':all(s['base_ray_z'] is not None for s in samples),'ray_algebraic_agreement':all(s['ray_minus_algebraic'] is not None and abs(s['ray_minus_algebraic'])<=HEIGHT_EPS for s in samples),'positive_minimum_thickness':bool(all_source_heights) and 239-.005-max(all_source_heights)>0,'all_backing_interfaces_sampled_within_0_02':all(s['backing_gap_to_239'] is not None and abs(s['backing_gap_to_239'])<=.02 for s in samples),'scene_unchanged':before==after,'file_hash_unchanged':before_hash==after_hash}
result={'assignment':'P03_CARRIER_SOURCE_PROBE','candidate_sha256':before_hash,'input_hash_after':after_hash,'source_fingerprints':{n:digest(g) for n,g in G.items()},'criteria':criteria,'source_feasible':all(criteria.values()),'nominal_footprint':{'cells':cells,'area':domain_area,'construction_epsilon_proposed':1e-6},'tolerances':{'area':AREA_EPS,'height':HEIGHT_EPS,'xy_hole_interval':XY_EPS,'barycentric':BARY_EPS,'bearing_acceptance':.02},'classification':{role:sum(t['role']==role for t in base) for role in ['upper','lower','vertical']},'base_topology':{'nonmanifold_edges':sum(len(x)!=2 for x in edges.values()),'zero_area_triangles':sum(t['area3d']<1e-8 for t in base),'triangles':len(base)},'coverage':coverage,'overlaps':overlap_records,'shared_upper_edges':shared,'backing_interface_coverage':backing_coverage,'source_height_range':[min(all_source_heights),max(all_source_heights)] if all_source_heights else None,'minimum_proposed_thickness':239-.005-max(all_source_heights) if all_source_heights else None,'actual_carrier_footprint':{'union_area':actual_union['union_area'],'nominal_intersection_area':inside,'outside_nominal_area':max(0,actual_union['union_area']-inside),'missing_nominal_area':max(0,domain_area-inside),'note':'Actual failed carrier triangle projection union, includes both upper/lower faces without double-counting; no geometry adjusted'},'sample_counts':{'total':len(samples),'algebraic_missing':sum(not x['source_hits'] for x in samples),'ray_missing':sum(x['base_ray_z'] is None for x in samples),'backing_missing':sum(x['backing_first_up_z'] is None for x in samples)},'objects_protected':len(before['objects']),'modeling_attempts':0,'inherited_failures':'carrier.06, base visual streaks, optics, other sectors and emission unresolved; no modeling/visual/full-core acceptance','environment':{'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'platform':platform.platform(),'machine':platform.machine(),'processor':platform.processor(),'enabled_addons':list(bpy.context.preferences.addons.keys()),'renderer_read_only':bpy.context.scene.render.engine,'script_sha256':hash_file(Path(__file__))},'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
for n,d in [('source_geometry',{'geometries':G,'classified_triangles':R}),('source_pieces',pieces),('samples',samples),('backing_interface',back_pieces),('scene_before',before),('scene_after',after),('probe_result',result)]:
 (RUN/'data'/(n+'.json')).write_text(json.dumps(d,indent=2))
print(json.dumps({'criteria':criteria,'counts':result['sample_counts'],'footprint':result['actual_carrier_footprint'],'thickness':result['minimum_proposed_thickness'],'seconds':result['seconds']}))
assert before==after and before_hash==after_hash,'Read-only invariant failed'

"""P04 immutable read-only source probe. No scene creation/mutation/save/render."""
import sys,json,time,resource,hashlib,platform,ast,math
from pathlib import Path
sys.dont_write_bytecode=True
import bpy,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent;INP=json.loads((RUN/'data/inputs.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();T=time.monotonic();before={k:sha(ROOT/v['path']) for k,v in INP.items()};assert all(before[k]==v['sha256'] for k,v in INP.items())
BASE=ROOT/INP['baseline']['path'];R3=ROOT/INP['original_candidate']['path'];assert Path(bpy.data.filepath)==BASE

def extract(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();verts=[list(o.matrix_world@v.co) for v in m.vertices];tris=[{'vertex_indices':list(t.vertices),'polygon_index':t.polygon_index} for t in m.loop_triangles];bm=bmesh.new();bm.from_mesh(m);top={'nonmanifold_edges':sum(not x.is_manifold for x in bm.edges),'boundary_edges':sum(x.is_boundary for x in bm.edges),'degenerate_faces':sum(x.calc_area()<1e-7 for x in bm.faces)};bm.free();e.to_mesh_clear();return {'object':o.name,'world_matrix':[list(x) for x in o.matrix_world],'vertices':verts,'triangles':tris,'topology':top,'materials':[m.name if m else None for m in o.data.materials],'aabb':[[min(v[i] for v in verts) for i in range(3)],[max(v[i] for v in verts) for i in range(3)]]}
source={n:extract(bpy.data.objects[n]) for n in ['hull.upper','hull.lower','ext.repair_skin.upper','ext.repair_skin.lower']}
(RUN/'data/source_geometry.json').write_text(json.dumps(source))
# Footprints are literal approved R3 build parameters, not the defective evaluated outline.
footprints={}
for node in ast.walk(ast.parse((ROOT/INP['original_design_build']['path']).read_text())):
 if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='P' and len(node.args)>=2 and isinstance(node.args[0],ast.Constant):
  if node.args[0].value in ['shield.inner.','shield.root.']:footprints['B14.'+node.args[0].value+'1']=ast.literal_eval(node.args[1])
assert len(footprints)==2
for n,p in footprints.items():assert p==[tuple(x) for x in json.loads((ROOT/INP['frozen_footprint_parameters']['path']).read_text())[n]]

def inside(p,poly):
 x,y=p;odd=False
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if (a[1]>y)!=(b[1]>y) and x<(b[0]-a[0])*(y-a[1])/(b[1]-a[1])+a[0]:odd=not odd
 return odd
alltri=[]
for sn,g in source.items():
 if 'upper' not in sn:continue
 for ti,tr in enumerate(g['triangles']):
  a,b,c=[g['vertices'][j] for j in tr['vertex_indices']];u=[b[j]-a[j] for j in range(3)];v=[c[j]-a[j] for j in range(3)];nn=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];den=nn[2]
  if abs(den)<1e-8:continue
  norm=math.sqrt(sum(x*x for x in nn));alltri.append({'source_object':sn,'triangle_index':ti,'polygon_index':tr['polygon_index'],'vertices':[a,b,c],'den':den,'normal':[x/norm for x in nn],'bbox':[[min(p[j] for p in [a,b,c]) for j in range(2)],[max(p[j] for p in [a,b,c]) for j in range(2)]]})

def hits(pool,x,y):
 out=[]
 for t in pool:
  lo,hi=t['bbox']
  if not(lo[0]-1e-5<=x<=hi[0]+1e-5 and lo[1]-1e-5<=y<=hi[1]+1e-5):continue
  a,b,c=t['vertices'];den=t['den'];u=((x-a[0])*(c[1]-a[1])-(y-a[1])*(c[0]-a[0]))/den;v=((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/den
  if u>=-1e-7 and v>=-1e-7 and u+v<=1+1e-7:out.append({'z':a[2]+u*(b[2]-a[2])+v*(c[2]-a[2]),'source_object':t['source_object'],'triangle_index':t['triangle_index'],'polygon_index':t['polygon_index'],'normal':t['normal'],'barycentric':[1-u-v,u,v]})
 return sorted(out,key=lambda x:x['z'],reverse=True)
probes={}
for n,poly in footprints.items():
 lo=[min(p[i] for p in poly) for i in range(2)];hi=[max(p[i] for p in poly) for i in range(2)];pool=[t for t in alltri if all(t['bbox'][1][i]>=lo[i] and t['bbox'][0][i]<=hi[i] for i in range(2))];rows=[];grid={}
 for ix in range(math.ceil((hi[0]-lo[0])/5)+1):
  x=lo[0]+ix*5
  for iy in range(math.ceil((hi[1]-lo[1])/5)+1):
   y=lo[1]+iy*5
   if inside((x,y),poly):
    hh=hits(pool,x,y);layers=[]
    for h in hh:
     if not layers or abs(h['z']-layers[-1]['z'])>.01:layers.append(h)
    row={'xy':[x,y],'kind':'interior_grid','all_hits':hh,'distinct_layers':layers};rows.append(row);grid[(ix,iy)]=row
 for ei,(a,b) in enumerate(zip(poly,poly[1:]+poly[:1])):
  for j in range(41):
   x=a[0]+(b[0]-a[0])*j/40;y=a[1]+(b[1]-a[1])*j/40;hh=hits(pool,x,y);rows.append({'xy':[x,y],'kind':'boundary','edge':ei,'edge_t':j/40,'all_hits':hh})
 jumps=[]
 for (ix,iy),r in grid.items():
  for q in [(ix+1,iy),(ix,iy+1)]:
   s=grid.get(q)
   if s and r['all_hits'] and s['all_hits']:
    dz=s['all_hits'][0]['z']-r['all_hits'][0]['z']
    if abs(dz)>8:jumps.append({'from':r['xy'],'to':s['xy'],'dz':dz,'from_source':r['all_hits'][0],'to_source':s['all_hits'][0]})
 area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))/2;valid=[r['all_hits'][0]['z'] for r in rows if r['all_hits']]
 probes[n]={'polygon_xy':poly,'signed_area':area,'area':abs(area),'winding':'CCW' if area>0 else 'CW','outline_provenance':INP['original_design_build'],'source_pool':pool,'query_count':len(rows),'query_success':len(valid),'query_failed':len(rows)-len(valid),'highest_z_range':[min(valid),max(valid)],'multilayer_grid_queries':sum(len(r.get('distinct_layers',[]))>1 for r in rows),'discontinuities_over8m_per5m':jumps,'samples':rows}
(RUN/'data/source_probe.json').write_text(json.dumps(probes,indent=2))
# Read R3 without copying any objects into the source scene.
bpy.ops.wm.open_mainfile(filepath=str(R3));bpy.context.view_layer.update();names=list(footprints)+['B14.shield.upper.1','B14.shield.lower.1','B14.shield.outer.1','B14.shoulder.inner.1','B14.spear.flank.1'];reference={n:extract(bpy.data.objects[n]) for n in names};thickness={}
for n,g in reference.items():
 if n in footprints:continue
 tree=BVHTree.FromPolygons(g['vertices'],[t['vertex_indices'] for t in g['triangles']],all_triangles=True);lo,hi=g['aabb'];rows=[]
 for ix in range(1,20):
  for iy in range(1,20):
   x=lo[0]+(hi[0]-lo[0])*ix/20;y=lo[1]+(hi[1]-lo[1])*iy/20;top,normal,ti,dd=tree.ray_cast(Vector((x,y,2000)),Vector((0,0,-1)),4000)
   if top is None:continue
   if normal.z<0:normal=-normal
   p,nn,bi,dist=tree.ray_cast(top-normal*.001,-normal,12)
   rows.append({'xy':[x,y],'top':list(top),'top_triangle':ti,'normal_up':list(normal),'bottom':list(p) if p is not None else None,'bottom_triangle':bi,'normal_thickness':dist+.001 if p is not None else None})
 vals=sorted(r['normal_thickness'] for r in rows if r['normal_thickness'] is not None);thickness[n]={'topology':g['topology'],'eligible_as_valid_neighbor':not any(g['topology'].values()),'interior_top_query_hits':len(rows),'thickness_success':len(vals),'thickness_failed':len(rows)-len(vals),'normal_thickness_summary':{'min':min(vals),'median':vals[len(vals)//2],'max':max(vals)} if vals else None,'top_z_range':[min(r['top'][2] for r in rows),max(r['top'][2] for r in rows)] if rows else None,'samples':rows}
(RUN/'data/r3_reference_geometry.json').write_text(json.dumps(reference));(RUN/'data/neighbor_thickness.json').write_text(json.dumps(thickness,indent=2));after={k:sha(ROOT/v['path']) for k,v in INP.items()};assert before==after
report={'scope':'readonly actual v06/R3 extraction; failed A4 never used as normal envelope','footprints':{n:{k:v for k,v in p.items() if k not in ['source_pool','samples','discontinuities_over8m_per5m']}|{'discontinuity_pairs':len(p['discontinuities_over8m_per5m'])} for n,p in probes.items()},'neighbors':{n:{k:v for k,v in x.items() if k!='samples'} for n,x in thickness.items()},'input_hashes_before':before,'input_hashes_after':after,'environment':{'blender':bpy.app.version_string,'binary':bpy.app.binary_path,'platform':platform.platform(),'renderer':bpy.context.scene.render.engine},'performance':{'seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},'model_changed':False,'status':'measured; numeric support proposal pending'};(RUN/'data/inspect_result.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))

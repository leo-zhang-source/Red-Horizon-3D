"""P09 actual base geometry/shading diagnosis only. No object/mesh edits, new geometry or saves."""
import sys,time,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from read_utils import *
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent;T=time.monotonic()
refs=json.loads((RUN/'data/inputs.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for r in refs:assert sha(ROOT/r['path'])==r['sha256'],r['path']
versions={'R3':refs[4],'a4':refs[5],'t0':refs[0]};names=['B14.core.base.05','B14.core.base.04','B14.core.base.07','B16.core.contact.carrier.05','B16.core.band_backing.05']
def angle(a,b):return math.degrees(math.acos(max(-1,min(1,Vector(a).normalized().dot(Vector(b).normalized())))))
def extract(o,evaluated):
 eo=o.evaluated_get(bpy.context.evaluated_depsgraph_get()) if evaluated else o;m=eo.to_mesh() if evaluated else o.data;m.calc_loop_triangles();matrix=eo.matrix_world;normal_matrix=matrix.to_3x3().inverted().transposed();verts=[list(matrix@v.co) for v in m.vertices]
 try:corner=[list((normal_matrix@x.vector).normalized()) for x in m.corner_normals];corner_error=None
 except Exception as e:corner=[];corner_error=str(e)
 polys=[]
 for p in m.polygons:
  points=[Vector(verts[j]) for j in p.vertices];center=sum(points,Vector())/len(points);n=(normal_matrix@p.normal).normalized();nonplanar=max(abs((v-center).dot(n)) for v in points)
  polys.append({'id':p.index,'vertices':list(p.vertices),'loops':list(p.loop_indices),'normal':list(n),'smooth':p.use_smooth,'material_index':p.material_index,'nonplanarity_m':nonplanar})
 tris=[]
 for j,t in enumerate(m.loop_triangles):
  points=[Vector(verts[k]) for k in t.vertices];n=(points[1]-points[0]).cross(points[2]-points[0]);ar=n.length/2;n=n.normalized();c=sum(points,Vector())/3;r=math.hypot(c.x,c.y+67.5);radial=Vector((c.x/r,(c.y+67.5)/r,0)) if r else Vector((1,0,0));tangent=Vector((-radial.y,radial.x,0));cn=[corner[k] for k in t.loops] if corner else [];lengths=[(points[i]-points[(i+1)%3]).length for i in range(3)]
  tris.append({'id':j,'polygon':t.polygon_index,'vertices':list(t.vertices),'loops':list(t.loops),'xyz':[list(p) for p in points],'center':list(c),'radius':r,'normal':list(n),'normal_radial':n.dot(radial),'normal_tangential':n.dot(tangent),'normal_z':n.z,'area':ar,'aspect':max(lengths)**2/(4*math.sqrt(3)*ar) if ar else None,'geometric_slope_degrees':math.degrees(math.acos(min(1,abs(n.z)))),'split_corner_normals':cn,'max_split_vs_geometric_degrees':max(angle(n,x) for x in cn) if cn else None,'smooth':polys[t.polygon_index]['smooth'],'material_index':t.material_index,'role':'upper' if n.z>1e-6 else 'lower' if n.z < -1e-6 else 'wall','radial_band':'inner151_178' if r<178 else 'outer178_193'})
 edges={}
 for t in tris:
  for a,b in zip(t['vertices'],t['vertices'][1:]+t['vertices'][:1]):edges.setdefault(tuple(sorted((a,b))),[]).append(t['id'])
 adjacency=[]
 for edge,ids in edges.items():
  if len(ids)!=2:continue
  a,b=[tris[i] for i in ids];mid=[(verts[edge[0]][k]+verts[edge[1]][k])/2 for k in range(3)];adjacency.append({'edge':list(edge),'xyz':[verts[k] for k in edge],'triangles':ids,'polygon_ids':[a['polygon'],b['polygon']],'roles':[a['role'],b['role']],'angle_degrees':angle(a['normal'],b['normal']),'midpoint':mid,'radius':math.hypot(mid[0],mid[1]+67.5),'same_polygon':a['polygon']==b['polygon']})
 attrs=[]
 for a in m.attributes:
  rec={'name':a.name,'domain':a.domain,'data_type':a.data_type,'count':len(a.data)}
  if a.name in ['sharp_edge','sharp_face'] and len(a.data):rec['true_count']=sum(bool(x.value) for x in a.data)
  attrs.append(rec)
 result={'object':o.name,'evaluated':evaluated,'vertices':verts,'polygons':polys,'triangles':tris,'corner_normals':corner,'corner_normal_read_error':corner_error,'has_custom_normals':getattr(m,'has_custom_normals',None),'normals_domain':getattr(m,'normals_domain',None),'attributes':attrs,'adjacent_triangles':adjacency,'nonmanifold_triangle_edges':[{'edge':list(e),'triangle_ids':ids} for e,ids in edges.items() if len(ids)!=2],'materials':[{'slot':i,'name':mat.name if mat else None,'node_record':node_record(mat) if mat else None} for i,mat in enumerate(m.materials)],'modifiers':[{'name':x.name,'type':x.type,'show_viewport':x.show_viewport,'show_render':x.show_render} for x in o.modifiers]}
 if evaluated:eo.to_mesh_clear()
 return result
output={};summaries={};protection={}
for label,ref in versions.items():
 path=ROOT/ref['path'];beforehash=sha(path);bpy.ops.wm.open_mainfile(filepath=str(path));before=scene_snapshot();data={}
 for name in names:
  if name not in bpy.data.objects:continue
  o=bpy.data.objects[name];raw=extract(o,False);ev=extract(o,True);data[name]={'raw':raw,'evaluated':ev,'raw_vs_evaluated_coordinates_equal':raw['vertices']==ev['vertices'],'raw_vs_evaluated_polygons_equal':[p['vertices'] for p in raw['polygons']]==[p['vertices'] for p in ev['polygons']],'raw_vs_evaluated_corner_normals_equal':raw['corner_normals']==ev['corner_normals']}
 after=scene_snapshot();assert before==after and beforehash==sha(path),'Read-only scene/file changed';protection[label]={'objects':len(before['objects']),'scene_exact':before==after,'file_sha_before':beforehash,'file_sha_after':sha(path)};output[label]=data;summaries[label]={}
 for name,d in data.items():
  e=d['evaluated'];ts=e['triangles'];stat={'vertices':len(e['vertices']),'polygons':len(e['polygons']),'triangles':len(ts),'smooth_faces':sum(p['smooth'] for p in e['polygons']),'custom_normals':e['has_custom_normals'],'modifiers':e['modifiers'],'material_faces':{str(i):sum(p['material_index']==i for p in e['polygons']) for i in range(len(e['materials']))},'raw_eval_coordinates_equal':d['raw_vs_evaluated_coordinates_equal'],'raw_eval_corner_normals_equal':d['raw_vs_evaluated_corner_normals_equal'],'degenerate_triangle_count':sum(t['area']<1e-8 for t in ts),'nonmanifold_triangle_edges':len(e['nonmanifold_triangle_edges']),'max_polygon_nonplanarity_m':max(p['nonplanarity_m'] for p in e['polygons']),'max_split_vs_geometric_degrees':max((t['max_split_vs_geometric_degrees'] for t in ts if t['max_split_vs_geometric_degrees'] is not None),default=None),'bands':{}}
  for band in ['inner151_178','outer178_193']:
   a=[t for t in ts if t['role']=='upper' and t['radial_band']==band];edge=[x for x in e['adjacent_triangles'] if x['roles']==['upper','upper'] and (x['radius']<178)==(band=='inner151_178')]
   if a:stat['bands'][band]={'upper_triangles':len(a),'slope_min':min(t['geometric_slope_degrees'] for t in a),'slope_max':max(t['geometric_slope_degrees'] for t in a),'max_abs_tangent_normal':max(abs(t['normal_tangential']) for t in a),'max_adjacent_dihedral':max((x['angle_degrees'] for x in edge),default=0),'dihedral_over5_count':sum(x['angle_degrees']>5 for x in edge),'dihedral_over20_count':sum(x['angle_degrees']>20 for x in edge),'top_dihedrals':sorted(edge,key=lambda x:x['angle_degrees'],reverse=True)[:12],'max_aspect':max(t['aspect'] or 0 for t in a)}
  if name.startswith('B14.core.base.'):
   ups=[t for t in ts if t['role']=='upper'];polys=[ccw([p[:2] for p in t['xyz']]) for t in ups];u=union_analysis(polys)
   overlaps=[]
   for pair in u['overlaps']:
    a,b=ups[pair['a']],ups[pair['b']];overlaps.append({'triangle_ids':[a['id'],b['id']],'projected_area':pair['area'],'polygon':pair['polygon'],'height_differences':[height(a,p)-height(b,p) for p in pair['polygon']]})
   stat['upper_projection']={'sum_area':sum(area(p) for p in polys),'union_area':u['union_area'],'positive_area_overlaps':overlaps}
  summaries[label][name]=stat
base_a=output['a4']['B14.core.base.05'];base_t=output['t0']['B14.core.base.05'];summary={'versions':summaries,'protection':protection,'a4_t0_base05_record_identical':base_a==base_t,'a4_t0_base04_record_identical':output['a4']['B14.core.base.04']==output['t0']['B14.core.base.04'],'a4_t0_base07_record_identical':output['a4']['B14.core.base.07']==output['t0']['B14.core.base.07'],'candidate_sha256':refs[0]['sha256'],'source_paths':versions,'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'seconds':time.monotonic()-T,'peak_rss_bytes_macos':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'model_changed':False}
prov_path=(ROOT/refs[0]['path']).parent.parent/'data/provenance_t0.json';prov=json.loads(prov_path.read_text());ids=sorted(set(x['source_triangle'] for x in prov['lower_polygons']));triangles=output['t0']['B14.core.base.05']['evaluated']['triangles'];support=[triangles[i] for i in ids]
summary['accepted_carrier_support']={'provenance_path':str(prov_path.relative_to(ROOT)),'provenance_sha256':sha(prov_path),'source_triangle_ids':ids,'source_polygon_ids':sorted(set(t['polygon'] for t in support)),'source_vertices':sorted(set(j for t in support for j in t['vertices'])),'actual_support_triangle_fingerprint':digest([{'id':t['id'],'xyz':t['xyz']} for t in support]),'support_radius_range':[min(math.hypot(p[0],p[1]+67.5) for t in support for p in t['xyz']),max(math.hypot(p[0],p[1]+67.5) for t in support for p in t['xyz'])],'meaning':'Actual entire source triangles intersecting accepted carrier; preserve these full faces conservatively, not only sampled footprint'}
(RUN/'data/actual_base_geometry.json').write_text(json.dumps(output,indent=2));(RUN/'data/base_summary.json').write_text(json.dumps(summary,indent=2));print(json.dumps(summary))

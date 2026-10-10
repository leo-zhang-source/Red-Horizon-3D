"""P-requested read-only scope repair; preserve all first extraction evidence."""
from pathlib import Path
import sys,json,hashlib,time,resource,collections,math
sys.dont_write_bytecode=True
import bpy,bmesh
from mathutils import Matrix,Vector
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1];sys.path.insert(0,str(RUN/'scripts'))
from scene_records import snapshot,hashdata
D=json.loads((RUN/'data/dispatch.json').read_text());M=json.loads((ROOT/D['module_manifest']['path']).read_text());P=json.loads((ROOT/D['parameters']['path']).read_text());T=time.monotonic();owned=M['roots']+M['support_geometry_ids']+M['body_rigid_only_ids'];checks=[]
def ck(name,ok,detail):checks.append({'name':name,'passed':bool(ok),'detail':detail})
def geometry():
 out={};dg=bpy.context.evaluated_depsgraph_get()
 for o in bpy.data.objects:
  d={'type':o.type,'parent':o.parent.name if o.parent else None,'matrix':[list(r) for r in o.matrix_world]}
  if o.type=='MESH':
   eo=o.evaluated_get(dg);m=eo.to_mesh();m.calc_loop_triangles();d['evaluated_matrix']=[list(row) for row in eo.matrix_world];d['object_evaluated_matrix_maxdiff']=max(abs(o.matrix_world[i][j]-eo.matrix_world[i][j]) for i in range(4) for j in range(4));d.update(vertices=[list(eo.matrix_world@v.co) for v in m.vertices],local_vertices=[list(v.co) for v in m.vertices],triangles=[list(t.vertices) for t in m.loop_triangles],raw_vertices=[list(v.co) for v in o.data.vertices],raw_polygons=[list(p.vertices) for p in o.data.polygons],material_indices=[p.material_index for p in o.data.polygons],materials=[x.name if x else None for x in o.data.materials]);eo.to_mesh_clear()
  out[o.name]=d
 return out
cand=snapshot();cg=geometry();candidate_path=bpy.data.filepath;topology={}
for n in M['support_geometry_ids']:
 o=bpy.data.objects[n];bm=bmesh.new();bm.from_mesh(o.data);edges=collections.Counter(tuple(sorted((a,b))) for t in cg[n]['triangles'] for a,b in zip(t,t[1:]+t[:1]));bad=sum(v!=2 for v in edges.values());zero=sum((Vector(cg[n]['vertices'][t[1]])-Vector(cg[n]['vertices'][t[0]])).cross(Vector(cg[n]['vertices'][t[2]])-Vector(cg[n]['vertices'][t[0]])).length==0 for t in cg[n]['triangles']);volume=bm.calc_volume(signed=True)*o.matrix_world.to_3x3().determinant();manifold=all(e.is_manifold for e in bm.edges);contiguous=all(e.is_contiguous for e in bm.edges);bm.free();topology[n]={'edge_incidence_bad':bad,'manifold':manifold,'consistent_orientation':contiguous,'zero_triangles':zero,'volume':volume};ck('closed positive support '+n,bad==0 and manifold and contiguous and zero==0 and volume>0,topology[n])
pose_rows=[];yaw=bpy.data.objects['B14.laser.yaw'];pitch=bpy.data.objects['B14.laser.pitch'];yb=yaw.matrix_world.copy();pb=pitch.matrix_world.copy();y0=Vector(P['roots']['yaw']);p0=Vector(P['roots']['pitch']);pitch_ids=[n for n in owned if cg[n]['parent']=='B14.laser.pitch'];ck('13 actual pitch children',len(pitch_ids)==13,pitch_ids)
for ya in [-25,-20,-15,-12.5,-10,-5,0,5,10,12.5,15,20,25]:
 for pa in [0,2.5,5,7.5,10,12.5,15,17.5,20]:
  Y=Matrix.Translation(y0)@Matrix.Rotation(math.radians(ya),4,'Z')@Matrix.Translation(-y0);Q=Matrix.Translation(p0)@Matrix.Rotation(math.radians(-pa),4,'X')@Matrix.Translation(-p0)
  yaw.matrix_world=Y@yb;bpy.context.view_layer.update();pitch.matrix_world=Y@Q@pb;bpy.context.view_layer.update();pose_rows.append({'yaw':ya,'pitch':pa,'matrices':{n:[list(r) for r in bpy.data.objects[n].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world] for n in owned},'object_matrices':{n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in owned}})
yaw.matrix_world=yb;bpy.context.view_layer.update();pitch.matrix_world=pb;bpy.context.view_layer.update()
# Never save diagnostics or source changes. Explicit read-only file opens.
bpy.ops.wm.open_mainfile(filepath=str(ROOT/D['input_model']['path']));src=snapshot();sg=geometry()
protected=M['protected_non_target_ids'];diff=[n for n in protected if cand['objects'].get(n)!=src['objects'].get(n)];ck('1913 protected raw/evaluated records',not diff,{'count':len(protected),'differences':diff})
for k in ['materials','worlds','presentation']:ck('original '+k,cand[k]==src[k],{'same':cand[k]==src[k]})
ck('exact1938 IDs',set(cg)==set(sg) and len(cg)==1938,{'count':len(cg)})
for n in M['body_rigid_only_ids']:
 a,b=cg[n],sg[n];rawsame=all(a[k]==b[k] for k in ['raw_vertices','raw_polygons','materials','material_indices']);err=max(abs(v[k]-u[k]-P['body_delta_from_B24'][k]) for v,u in zip(a['vertices'],b['vertices']) for k in range(3));ck('body raw and rigid '+n,rawsame and err<=1e-4,{'raw_same':rawsame,'world_delta_max_error':err})
vc=max(v[2] for n in M['body_rigid_only_ids'] for v in cg[n]['vertices']);ck('neutral body max182.5',abs(vc-182.5)<=1e-4,vc)
for n in owned:ck('parent '+n,cg[n]['parent']==sg[n]['parent'],cg[n]['parent'])
tri_total=sum(len(v.get('triangles',[])) for v in cg.values());tri_owned=sum(len(cg[n].get('triangles',[])) for n in owned);ck('triangle budgets',tri_total<=110000 and tri_owned<=8000,{'owned':tri_owned,'total':tri_total})
v06=next(x for x in D['inputs'] if x['path'].endswith('mantis_lux_exterior_v06.blend'));bpy.ops.wm.open_mainfile(filepath=str(ROOT/v06['path']));orig=geometry();refpath=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json';assert hashlib.sha256(refpath.read_bytes()).hexdigest()=='701acfb9aca85d98f97c46b30d1bf1853be7e849df6d4220de02133d6b81cf68';frozen=json.loads(refpath.read_text())['restored'];missing=sorted(frozen);assert all(n in orig for n in missing);restored={n:orig[n] for n in missing};identity=[]
for n in missing:
 mismatches=[k for k in ['type','parent','matrix','materials','vertices','triangles'] if orig[n][k]!=frozen[n][k]];identity.append({'id':n,'mismatch_fields':mismatches,'in_current_candidate':n in cg});ck('restored reference identity '+n,not mismatches and n not in cg,identity[-1])
ck('22 original restoration refs',set(restored)==set(frozen) and len(restored)==22,identity)
for label,g in [('candidate',cg),('source',sg),('original_v06',orig)]:
 diffs={n:d['object_evaluated_matrix_maxdiff'] for n,d in g.items() if d['type']=='MESH' and d['object_evaluated_matrix_maxdiff']!=0};ck(label+' actual evaluated world equality',not diffs,{'mesh_count':sum(d['type']=='MESH' for d in g.values()),'differences':diffs,'extraction_uses':'evaluated object world matrix regardless of equality'})
pose_diff=max(abs(r['matrices'][n][i][j]-r['object_matrices'][n][i][j]) for r in pose_rows for n in owned for i in range(4) for j in range(4));ck('all117poses evaluated world equality',pose_diff==0,pose_diff)
for n in ['laser.mount','weapon.0.mount','weapon.1.mount']:
 err=max(abs(cg[n]['matrix'][i][j]-orig[n]['matrix'][i][j]) for i in range(4) for j in range(4));ck('original mount '+n,err<=1e-5,err)
external={n:v for n,v in cg.items() if n not in owned and v['type']=='MESH'};external.update({n:v for n,v in restored.items() if v['type']=='MESH'});ck('complete external mesh inventory',len(external)==1857 and sum(len(v['triangles']) for v in external.values())==96573,{'meshes':len(external),'triangles':sum(len(v['triangles']) for v in external.values())})
(RUN/'data/actual_geometry_r2.json').write_text(json.dumps({'candidate':cg,'source':sg,'restored':restored,'source_deck':{n:orig[n] for n in ['hull.upper','ext.repair_skin.upper'] if n in orig}}));(RUN/'data/actual_pose_matrices_r2.json').write_text(json.dumps(pose_rows));(RUN/'data/reopened_snapshot_r2.json').write_text(json.dumps(cand));(RUN/'data/support_topology_r2.json').write_text(json.dumps(topology,indent=2))
out={'checks':checks,'failed':[r for r in checks if not r['passed']],'candidate':candidate_path,'seconds':time.monotonic()-T,'rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'pose_count':len(pose_rows),'pitch_child_count':len(pitch_ids),'scope':'reopened actual mesh/preservation/motion transforms; surface intersection, contact areas and full sweep separate'};(RUN/'data/reopen_check_r2.json').write_text(json.dumps(out,indent=2));print(json.dumps({k:v for k,v in out.items() if k!='checks'},indent=2));assert not out['failed'],'Actual reopening checks failed; no repair'

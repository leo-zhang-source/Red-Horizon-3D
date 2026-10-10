"""P11 one final isolated geometry correction. Never run until immutable registration."""
from pathlib import Path
import json,hashlib,sys,time,subprocess,resource,platform
sys.dont_write_bytecode=True;R=Path(__file__).resolve().parent.parent;ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());sys.path.insert(0,str(R/'scripts'))
import bpy
from scene_records import snapshot,record,extended
T=time.monotonic();P=json.loads((R/'data/parameters.json').read_text());inputs=json.loads((R/'data/inputs.json').read_text());mapping=json.loads((ROOT/P['mapping']).read_text());state=json.loads((R/'data/state.json').read_text())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def dump(name,d): (R/'data'/name).write_text(json.dumps(d,indent=2))
assert not (R/P['candidate']).exists(),'Never overwrite the single attempted candidate'
for q in inputs:assert sha(ROOT/q['path'])==q['sha256'],q['path']
assert state['build_command_started'] is False,'Attempt already started; no silent rerun'
state.update(status='final_model_command_started',build_command_started=True,remaining_final_correction=0,candidate=None);dump('state.json',state)
# Compile once as part of this exact registered operation. No adaptive correction loop.
result=subprocess.run([P['numeric_python'],str(R/'scripts/compile_mesh.py')],cwd=str(ROOT),capture_output=True,text=True)
(R/'logs/numeric_compiler_stdout.log').write_text(result.stdout);(R/'logs/numeric_compiler_stderr.log').write_text(result.stderr)
print(result.stdout);print(result.stderr);assert result.returncode==0,'Numerical compiler failed; preserve evidence and return P'
meshdata=json.loads((R/'data/compiled_mesh.json').read_text());base=ROOT/P['v06'];r3=ROOT/P['r3'];targets=P['targets'];restore=mapping['object_policy']['restore_only_new_objects'];protected=mapping['protection']['v06_unchanged_source_ids'];non=mapping['protection']['R3_unchanged_object_ids']
# Capture actual unchanged source in the same Blender runtime before opening contextual R3.
assert Path(bpy.data.filepath)==base
source=snapshot();source_ext={n:extended(bpy.data.objects[n]) for n in protected};restore_records={n:source['objects'][n] for n in restore};dump('actual_v06_snapshot.json',source);dump('actual_v06_extended.json',source_ext)
bpy.ops.wm.open_mainfile(filepath=str(r3));bpy.context.view_layer.update();before=snapshot();before_ext={n:extended(bpy.data.objects[n]) for n in before['objects']};dump('actual_r3_snapshot.json',before);dump('actual_r3_extended.json',before_ext)
assert len(bpy.data.objects)==1937;assert set(non)==set(before['objects'])-set(targets)
existing=set(bpy.data.objects);existing_names=set(bpy.data.objects.keys());matnames=set(bpy.data.materials.keys());assert not set(restore)&existing_names
with bpy.data.libraries.load(str(base),link=False) as (a,b):b.objects=list(restore)
for o in b.objects:bpy.context.scene.collection.objects.link(o)
for name in restore:
 o=bpy.data.objects[name];d=restore_records[name];o.parent=bpy.data.objects[d['parent']] if d['parent'] else None
 if hasattr(o.data,'materials'):
  for i,mn in enumerate(d['materials']):o.data.materials[i]=bpy.data.materials[mn] if mn else None
assert set(bpy.data.objects.keys())-existing_names==set(restore)
for m in list(bpy.data.materials):
 if m.name not in matnames and m.users==0:bpy.data.materials.remove(m)
bpy.context.view_layer.update();assert {n:record(bpy.data.objects[n]) for n in restore}==restore_records
for name in targets:
 o=bpy.data.objects[name];d=meshdata[name];old=o.data;mesh=bpy.data.meshes.new(name+'.P11.closed_body');mesh.from_pydata(d['vertices'],[],d['triangles']);mesh.update()
 for m in old.materials:mesh.materials.append(m)
 for j,attrname in enumerate(['rh_part_id','rh_foot_id','rh_surface_role','rh_bridge_domain']):
  attr=mesh.attributes.new(attrname,'INT','FACE');attr.data.foreach_set('value',[v[j] for v in d['face_attributes']])
 o.data=mesh
 # Old generating modifiers belong to the two edited geometries; new explicit closed solids need none.
 for modifier in list(o.modifiers):o.modifiers.remove(modifier)
 assert mesh.validate(verbose=True,clean_customdata=False) is False,'Blender changed generated mesh; stop'
 for poly in mesh.polygons:poly.use_smooth=False
bpy.context.view_layer.update();after=snapshot();after_ext={n:extended(bpy.data.objects[n]) for n in after['objects']};assert len(after['objects'])==1959
assert all(after_ext[n]==before_ext[n] for n in non),'R3 non-target changed'
assert all(after['objects'][n]==source['objects'][n] for n in protected),'Original source changed'
assert after['materials']==before['materials'] and after['worlds']==before['worlds'],'Materials/world changed'
for name in targets:
 for key in ['type','matrix','basis','parent','hide','properties','materials','collections']:
  assert after_ext[name][key]==before_ext[name][key],(name,key)
# Original source modifier/raw geometry records must match; collection linking differs for restore-only objects.
for name in protected:
 for key in source_ext[name]:
  if key!='collections':assert after_ext[name][key]==source_ext[name][key],(name,key)
triangles=0
for o in bpy.data.objects:
 if o.type=='MESH':
  e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();triangles+=len(m.loop_triangles);e.to_mesh_clear()
assert triangles<=400000
path=R/P['candidate'];path.parent.mkdir(parents=True,exist_ok=True);save_start=time.monotonic();bpy.ops.wm.save_as_mainfile(filepath=str(path));save_sec=time.monotonic()-save_start
report={'status':'candidate built; independent author reopen and visual validation pending','candidate':str(path.relative_to(ROOT)),'sha256':sha(path),'object_count':1959,'evaluated_triangles':triangles,'non_target_unchanged':len(non),'protected_source_unchanged':len(protected),'restored_exactly':restore,'timing':{'total_seconds':time.monotonic()-T,'save_seconds':save_sec,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},'environment':{'blender':bpy.app.version_string,'executable':bpy.app.binary_path,'renderer':bpy.context.scene.render.engine,'hardware':platform.platform(),'machine':platform.machine()},'compiler_report':'data/compiler_report.json','remaining_final_correction':0};dump('build_report.json',report);dump('candidate_snapshot.json',after);state.update(status='candidate_built_pending_author_checks',candidate={'path':str(path.relative_to(ROOT)),'sha256':sha(path)},next_action='Register independent actual reopen and original-light rendering; no additional geometry correction');dump('state.json',state);print(json.dumps(report,indent=2))

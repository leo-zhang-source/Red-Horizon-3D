"""Static input inventory, AST, hashes and synthetic-only fixtures; no real geometry."""
from pathlib import Path
import ast,sys,json,hashlib,subprocess
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
read=lambda p:json.loads(p.read_text())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(n,d):
    with (RUN/'data'/n).open('x') as f:json.dump(d,f,indent=2)
D=read(RUN/'data/dispatch.json');base=read(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47/data/registration_e0.json')
packet=read(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47/data/fixed_handoff.json');inputs={}
for q in D['inputs']+[D['contract']]+packet['files']+packet['inputs']:
    assert sha(ROOT/q['path'])==q['sha256'],q['path'];inputs[q['path']]=q
B38=Path('outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data')
manifest=read(ROOT/B38/'scene_manifest.json');owned=sorted(n for n,q in manifest['owned_objects'].items() if q['type']=='MESH');assert len(owned)==22
lic=read(ROOT/B38/'internal_joint_scope.json')['licenses'];refs=sorted(set(q['raw_reference']['object'] for q in lic));assert len(lic)==10 and len(refs)==4
actual_path=str(B38/'actual_geometry_r3.json');refpath=lic[0]['raw_reference']['mesh_file'];actual=read(ROOT/actual_path)['candidate'];old=read(ROOT/refpath)['current']
counts=[{'dataset':g,'object':n,'vertices':len(source[n]['vertices']),'triangles':len(source[n]['triangles'])} for g,names,source in [('candidate',owned,actual),('reference_original_world',refs,old)] for n in names]
scope={'actual_path':actual_path,'reference_path':refpath,'license_path':str(B38/'internal_joint_scope.json'),'map_path':'outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47/data/G0_reference_map.json','owned_ids':owned,'reference_ids':refs,'translation':[0,-16,-14],'input_triangle_count':sum(x['triangles'] for x in counts),'counts':counts,'ordered_license_copy':lic}
write('scene_manifest.json',scope)
asts={p.name:len(list(ast.walk(ast.parse(p.read_text())))) for p in sorted((RUN/'scripts').glob('*.py'))}
fixture=subprocess.run([sys.executable,str(RUN/'scripts/test_synthetic.py')],capture_output=True,text=True,timeout=30,check=True,env={**__import__('os').environ,'PYTHONDONTWRITEBYTECODE':'1'})
write('synthetic_result.json',json.loads(fixture.stdout))
write('static_audit.json',{'AST':asts,'schema_counts_only':counts,'input_triangle_count':scope['input_triangle_count'],'production_geometry_runs':0,'Blender_runs':0,'planned_order':'coordinate references sorted;22candidate sorted;4reference sorted','bounded_output':'64MiB total worker JSON,16MiB each','pair_classes':'All i<j within each of26meshes; no cross-object pairs; AABB strict separated or exact narrow, common edge/vertex/disjoint/first unknown'})
for p in list((RUN/'scripts').glob('*.py'))+list((RUN/'reports').glob('*.md'))+list((RUN/'data').glob('*.json'))+list((RUN/'logs').glob('01_*.log')):
    inputs[str(p.relative_to(ROOT))]=ref(p)
python=base['argv'][0];argv=[python,str(RUN/'scripts/run_neutral_supervised.py')];worker=[python,str(RUN/'scripts/worker_neutral.py')]
task=dict(base['task']);task.update(operation='inspect',task_evidence=ref(RUN/'reports/SPEC.md'),planning_assignment_id=D['assignment'],planning_contract=D['contract'],inputs=list(inputs.values()),commands_sha256=[hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest() for x in [argv,worker]],visual_acceptance=['Not visual; exact neutral representation and closed-component preflight only'])
runtime=[x for x in base['runtime_inputs'] if x['path']==python]
write('registration_neutral.json',{'task_id':'B49_JSON_NEUTRAL_PREFLIGHT','task':task,'argv':argv,'worker_argv':worker,'scope':scope,'candidate':base['candidate'],'runtime_inputs':runtime,'journal_timeout_seconds':320,'journal_log':str((RUN/'logs/03_registered_neutral.log').relative_to(ROOT)),'limits':{'overall_seconds':300,'worker_seconds':270,'supervisor_worker_cap':295,'RSS_bytes':3*1024**3,'cells':100000,'narrow_pairs':2000000,'output_bytes':64*1024**2,'file_bytes':16*1024**2},'Blender_runs':0,'model_writes':0,'automatic_retries':0})
write('state_prepared.json',{'assignment':D['assignment'],'status':'prepared_pending_P_registration','production_runs':0,'Blender_runs':0,'model_writes':0,'fixture_result':ref(RUN/'data/synthetic_result.json'),'scope':ref(RUN/'data/scene_manifest.json'),'next':'P read/register exact code, independent arithmetic audit, inputs and resource limits before one true preflight'})
print(json.dumps({'request':ref(RUN/'data/registration_neutral.json'),'project_inputs':len(inputs),'runtime_inputs':len(runtime),'input_triangles':scope['input_triangle_count'],'fixture_pass':json.loads(fixture.stdout)['passed'],'production_geometry_runs':0},indent=2))

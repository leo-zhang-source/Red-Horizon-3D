"""Static AST, metadata and hashes only. Never launches Blender."""
from pathlib import Path
import ast,json,hashlib,sys,platform,subprocess
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for x in iter(lambda:f.read(1048576),b''):h.update(x)
    return h.hexdigest()
def ref(p):return {'path':str(p.relative_to(ROOT)),'sha256':sha(p)}
def write(n,d):
    with (RUN/'data'/n).open('x') as f:json.dump(d,f,indent=2)
read=lambda p:json.loads(p.read_text())
D=read(RUN/'data/dispatch.json');base=read(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47/data/registration_e0.json')
packet=read(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2055_main_evidence_audit_v47/data/fixed_handoff.json');inputs={}
for q in D['inputs']+[D['contract']]+packet['files']+packet['inputs']:
    assert sha(ROOT/q['path'])==q['sha256'],q['path'];inputs[q['path']]=q
views=[{'id':'main_side','location':[600,-780,125],'target':[0,-780,125],'ortho_scale':320},
       {'id':'low_aft','location':[210,-1080,120],'target':[0,-790,104],'ortho_scale':310},
       {'id':'context','existing_camera':'V06_stern'}]
write('view_plan.json',{'views':views,'pose':'neutral','root_setters':0,'resolution':[1200,825],'samples':20,'engine':'CYCLES','device':'CPU','lighting':'unchanged','caption':'Frozen candidate diagnostic; continuous/internal checks incomplete; not accepted'})
hardware={'platform':platform.platform()}
for key in ['machdep.cpu.brand_string','hw.memsize']:
    x=subprocess.run(['/usr/sbin/sysctl','-n',key],capture_output=True,text=True,check=True);hardware[key]=x.stdout.strip()
write('hardware.json',hardware)
asts={}
for p in sorted((RUN/'scripts').glob('*.py')):
    tree=ast.parse(p.read_text());asts[p.name]=len(list(ast.walk(tree)))
    if p.name=='render_diagnostic.py':
        ops=[ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call) and ast.unparse(n.func).startswith('bpy.ops.')]
        assert ops==['bpy.ops.render.render'],ops
        writes=[ast.unparse(t) for n in ast.walk(tree) if isinstance(n,(ast.Assign,ast.AnnAssign,ast.AugAssign)) for t in (n.targets if isinstance(n,ast.Assign) else [n.target]) if isinstance(t,ast.Attribute)]
        allowed={'sys.dont_write_bytecode','scene.camera','scene.render.resolution_percentage','scene.render.filepath','camera_data.type','camera_data.clip_start','camera_data.clip_end','camera_data.ortho_scale','temp.location','temp.rotation_euler'}
        assert set(writes)<=allowed,writes
write('static_audit.json',{'AST':asts,'Blender_runs':0,'render_runs':0,'model_writes':0,'render_only_operator':True,'attribute_write_allowlist_passed':True,'views':3})
for p in list((RUN/'scripts').glob('*.py'))+list((RUN/'reports').glob('*.md'))+list((RUN/'data').glob('*.json')):
    inputs[str(p.relative_to(ROOT))]=ref(p)
python=base['argv'][0];argv=[python,str(RUN/'scripts/run_preview_supervised.py')]
blender=[base['blender_argv'][0],'--background','--factory-startup',str(ROOT/base['candidate']['path']),'--python-exit-code','1','--python',str(RUN/'scripts/render_diagnostic.py')]
task=dict(base['task']);task.update(operation='render',task_evidence=ref(RUN/'reports/SPEC.md'),planning_assignment_id=D['assignment'],planning_contract=D['contract'],inputs=list(inputs.values()),commands_sha256=[hashlib.sha256(json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()).hexdigest() for x in [argv,blender]],visual_acceptance=['Three original-light neutral diagnostic views, not model acceptance'])
write('registration_preview.json',{'task_id':'B50_READONLY_DIAGNOSTIC_RENDER','task':task,'argv':argv,'blender_argv':blender,'candidate':base['candidate'],'views':views,'runtime_inputs':base['runtime_inputs'],'journal_timeout_seconds':630,'journal_log':str((RUN/'logs/02_registered_preview.log').relative_to(ROOT)),'limits':{'seconds':600,'RSS_bytes':3*1024**3,'views':3,'pixels_each':990000,'samples':20},'allowed_existing_changes':['scene.camera','scene.render.resolution_percentage','scene.render.filepath'],'temporary_camera_ID':'B50_DIAGNOSTIC_CAMERA','root_setters':0,'model_saves':0})
write('state.json',{'assignment':D['assignment'],'role':'B_WEAPONS','status':'preview_prepared_pending_P_registration','model_writes':0,'Blender_runs':0,'render_execution_used':0,'views_rendered':0,'visual_review':'not_run','C_A_review':'pending','candidate':'unaccepted_B38','P02_used':2,'reserved_not_authorized':1,'next':'P inspect/register precise inner/outer command and assign sole heavy slot'})
write('scene_manifest.json',{'candidate':base['candidate'],'frozen_full_snapshot':ref(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/reopened_snapshot_r3.json'),'original_objects':1938,'owned':25,'protected':1913,'all_original_objects_unchanged':True,'temporary_objects':['B50_DIAGNOSTIC_CAMERA'],'temporary_camera_removed_finally':True,'no_scene_save':True})
print(json.dumps({'request':ref(RUN/'data/registration_preview.json'),'project_inputs':len(inputs),'runtime_inputs':2,'Blender_runs':0,'views_planned':3},indent=2))

"""Freeze exact command dependencies for P registration; no model operations."""
from pathlib import Path
import hashlib,json,sys
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());R=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def ref(p):return {'path':str(p),'sha256':sha(p)}
source='outputs/art/assets/mantis_lux/2026-10-08_1741_core_checkpoint_sector06_probe_v36/models/checkpoints/core05_outer_context_stage_checkpoint.blend'
candidate='outputs/art/assets/mantis_lux/2026-10-09_0053_carrier06_trial_v57/workfiles/carrier06_correction1.blend'
assert sha(source)=='0380b3f2496012a190714c2a6daed9c47646acbea4f341836f0aa23b5746674f'
assert sha(candidate)=='5d8cf2eb4ac3872e927a6e2437762a8efe3032258555d078fde61650aeda34a0'
I={'source':ref(source),'candidate':ref(candidate)};(R/'data/assembly_inputs.json').write_text(json.dumps(I,indent=2))
supervisor='outputs/art/assets/mantis_lux/2026-10-09_0053_carrier06_trial_v57/scripts/trial_supervisor.py';helper='outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/scripts/supervisor_support.py'
assert sha(supervisor)=='12465ba232f7ccd12574b74eaa9c27921b211db17b39bbc7ad9696ba3352f410'
assert sha(helper)=='b9e70114213f3eb21471c0c6322cce8d19fcbdd55ae62402927becc16b508b7e'
rel=R.relative_to(ROOT);request=rel/'data/request_assembly.json'
inputs=[ref(p) for p in [source,candidate,rel/'data/assembly_inputs.json',rel/'scripts/assemble_context.py',rel/'scripts/read_utils.py',supervisor,helper]]
d={'task_id':'P38_B58_ASSEMBLY','owner_thread_id':'01a11a29-9f49-7192-bd0a-cb0fe370a73c','hard_stop_at':'2026-10-09T01:53:48-07:00','outer_argv':['python3',supervisor,'--request',str(request)],'worker_argv':['/Applications/Blender.app/Contents/MacOS/Blender','-b','--python',str(rel/'scripts/assemble_context.py')],'inner_log':str(rel/'logs/03_assembly_blender.log'),'started_marker':str(rel/'data/assembly_started.json'),'result_path':str(rel/'data/assembly_supervisor_result.json'),'max_seconds':300,'rss_cap_bytes':3*1024**3,'candidate_attempt':None,'inputs':inputs}
(ROOT/request).write_text(json.dumps(d,indent=2));print(json.dumps({'request':ref(request),'inputs':inputs,'outer_argv':d['outer_argv'],'worker_argv':d['worker_argv']},indent=2))
s=json.loads((R/'data/state.json').read_text());s.update(status='fixed_candidate_request_pending_P',candidate=I['candidate'],next_action='P registration and heavy slot for assembly');(R/'data/state.json').write_text(json.dumps(s,indent=2))

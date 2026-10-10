from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
ref=lambda p:{'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
base=json.loads((R/'data/build_registration_a1_api_fix.json').read_text())
for op,script in [('check','check_sample.py'),('render','render_sample.py')]:
 d=json.loads(json.dumps(base));d['task_id']='B18_core_contact_'+op+'_a1';d['task']['operation']=op;d['task']['writes_model']=False;d['task']['write_scope']=None;d['argv'][-1]=str((R/'scripts'/script).relative_to(ROOT));d['task']['commands_sha256']=[hashlib.sha256(json.dumps(d['argv'],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()];d['task']['inputs']=[x for x in d['task']['inputs'] if not x['path'].endswith('build_sample.py')]+[ref(R/'scripts'/script),ref(R/'workfiles/core_contact_a1.blend'),ref(R/'data/scene_manifest.json')];d['review_note']='Read-only '+op+' of fixed a1 candidate; no model save. Render has one explicitly disclosed camera near-plane section at X6.';(R/'data'/(op+'_registration_a1.json')).write_text(json.dumps(d,indent=2))
s=R/'data/state.json';d=json.loads(s.read_text());d['candidate']=ref(R/'workfiles/core_contact_a1.blend');d['status']='a1_saved_unchecked';d['next_action']='P register independent check/render; B measures actual candidate';s.write_text(json.dumps(d,indent=2));print(ref(R/'workfiles/core_contact_a1.blend'))

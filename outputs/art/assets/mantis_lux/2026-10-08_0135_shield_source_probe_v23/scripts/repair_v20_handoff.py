from pathlib import Path
import json,hashlib,copy
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());OLD=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0012_surface_contact_sample_v20';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();src=OLD/'data/fixed_handoff.json';d=json.loads(src.read_text());delta=[x['path'] for x in d['files'] if sha(OLD/x['path'])!=x['sha256']];assert delta==['logs/22_freeze_handoff.log'],delta
r=copy.deepcopy(d);r['supersedes_metadata_only']={'path':str(src.relative_to(ROOT)),'sha256':sha(src),'reason':'journal creates empty running log before child freeze; old manifest hashed this still-open self log; completed log now bound. No model/image/input changes.'}
for x in r['files']:x['sha256']=sha(OLD/x['path'])
r['freeze_log_policy']='Only completed previous logs included. Current repair command log lives in v23 and is not in this manifest.';out=OLD/'data/fixed_handoff_r2.json';assert not out.exists();out.write_text(json.dumps(r,ensure_ascii=False,indent=2))
for x in r['files']:assert sha(OLD/x['path'])==x['sha256']
print(json.dumps({'new_manifest':str(out.relative_to(ROOT)),'sha256':sha(out),'original_manifest_preserved_sha256':sha(src),'changed_evidence_paths':delta,'model_changes':False,'files_checked':len(r['files'])}))

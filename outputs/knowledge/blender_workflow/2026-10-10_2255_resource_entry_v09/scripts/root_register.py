"""Register completed P52 evidence without promoting any model or role."""
from pathlib import Path
from datetime import datetime,timezone
import argparse,hashlib,json
B=Path(__file__).resolve().parents[1];ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file());P=ROOT/'outputs/knowledge/blender_workflow/2026-10-10_2255_resource_entry_plan_v52'
p=argparse.ArgumentParser();p.add_argument('--handoff-sha',required=True);a=p.parse_args()
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
load=lambda p:json.loads(p.read_text())
close=load(B/'data/closeout_receipt.json');handoff_path=P/'data/final_handoff_receipt.json';handoff=load(handoff_path)
assert sha(handoff_path)==a.handoff_sha and 'pending' not in handoff['status']
assert sha(B/'data/closeout_receipt.json') in json.dumps(handoff)
assert sha(B/'data/review/FINAL_REVIEW_RECEIPT.json') in json.dumps(handoff)
registry_path=ROOT/'docs/run_registry.json';registry=load(registry_path);registered=[]
for batch in (B,P):
    assert batch.name not in registry['runs'],'prior registration must not be overwritten'
    meta=load(batch/'data/registry_metadata.json');meta.pop('global_registration',None)
    hashes={rel:sha(batch/rel) for rel in meta['primary_outputs']}
    registry['runs'][batch.name]=meta;registered.append({'batch':batch.name,'status':meta['status'],'primary_output_sha256':hashes})
registry_path.write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n')
r={'registered_at':datetime.now(timezone.utc).isoformat(),'batches':registered,'decision':close['decision'],'P_handoff_sha256':sha(handoff_path),'installed':True,'production_paused':True,'model_operations':0}
with (B/'data/root/registration_receipt.json').open('x') as f:json.dump(r,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(r,ensure_ascii=False))

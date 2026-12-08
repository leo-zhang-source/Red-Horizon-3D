from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,time
start=time.monotonic();B=Path(__file__).resolve().parents[1];ROOT=next(p for p in B.parents if (p/'AGENTS.md').is_file())
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
registration=load(B/'data/root/registration_receipt.json')
for item in registration['batches']:
    for index in ('docs/PROJECT_INDEX.md','docs/project_catalog.json'):assert item['batch'] in (ROOT/index).read_text()
    batch=ROOT/'outputs/knowledge/blender_workflow'/item['batch']
    for rel,digest in item['primary_output_sha256'].items():assert sha(batch/rel)==digest
ops=['3298ee7e915248199104b64cb2327905','a77fdc0a178c4ec9b784338f3ebf4172']
for op in ops:
    d=load(B/'data/root/journal/operations'/(op+'.json'));assert d['status']=='completed' and d['confirmed'] and d['exitcode']==0
size=sum(p.stat().st_size for p in B.rglob('*') if p.is_file());assert size+8192<8388608
now=datetime.now(timezone.utc);assert now<datetime.fromisoformat(load(B/'data/root/activation.json')['hard_stop'])
r={'archived_at':now.isoformat(),'registration_sha256':sha(B/'data/root/registration_receipt.json'),'registration_operation':ops[0],'index_operation':ops[1],'sync_added_ids':['5bbeb00becf1','d9ab9d09016f'],'error_record':'77b000a92c35','verified_lesson':'0d3a41bee8bc','technical_batch_bytes_before_receipt':size,'root_archive_metadata_s':time.monotonic()-start,'prior_signed_artifacts_unchanged':True,'models_started':False,'production_paused':True}
with (B/'data/root/archive_receipt.json').open('x') as f:json.dump(r,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(r,ensure_ascii=False))

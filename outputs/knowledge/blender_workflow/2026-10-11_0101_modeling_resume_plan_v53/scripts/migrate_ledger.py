from pathlib import Path
import sys,json,hashlib,datetime,time
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
BATCH=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import resource_runtime as R
import journal_runtime as J
approval=json.loads((BATCH/'data/entry_install_approval.json').read_text())
assert approval['installation_approved'] is True
for name,sha in approval['source_hashes'].items():
 assert hashlib.sha256((ROOT/'tools'/name).read_bytes()).hexdigest()==sha, name
before=json.loads((BATCH/'data/before_resume.json').read_text())
base=ROOT/'config/resource_runtime'
for rel,sha in before['canonical_files'].items():
 assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==sha,rel
assert hashlib.sha256((ROOT/'config/blender_workflow_control.json').read_bytes()).hexdigest()==before['control_sha256']
start=time.monotonic()
with J.transaction(base):
 s=json.loads((base/'ledger.json').read_text())
 assert s['backend_sha256']=='370e1bd9d288c3836ffa98f6da992599af1c068d218048da894ca08845d3164a'
 assert s['operations']=={} and not any(s['slots'].values())
 assert not R.denied()
 s['backend_sha256']=R.CODE
 R.validate_ledger(s)
 J.atomic(base/'ledger.json',s)
elapsed=time.monotonic()-start
assert elapsed<.7
for rel,sha in before['canonical_files'].items():
 if rel!='config/resource_runtime/ledger.json':
  assert hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()==sha,rel
r={'at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'status':'empty_ledger_binding_migrated','backend_sha256':R.CODE,'ledger_sha256':hashlib.sha256((base/'ledger.json').read_bytes()).hexdigest(),'control_unchanged':True,'retained_historical_canonical_files':len(before['canonical_files'])-1,'gate_total_seconds':elapsed,'Blender_started':False}
(BATCH/'data/canonical_migration.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r))

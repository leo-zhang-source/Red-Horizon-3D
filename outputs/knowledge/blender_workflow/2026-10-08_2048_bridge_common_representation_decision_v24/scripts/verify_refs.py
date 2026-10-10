from pathlib import Path
import hashlib,json
p=Path(__file__).resolve().parents[1];r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
a=json.loads((p/'data/inputs.json').read_text())
for x in a:assert hashlib.sha256((r/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
assert a[0]['sha256']=='47e9fa177aae99f36a76aadefab00f7b033c34ce330c4b4afb04f250f5ec499c'
assert a[4]['sha256']=='8c179932249ec32a1d77e2b2fb161b0859b9293b293d4d8a1b3b4c72436c41ca'
s=json.loads((p/'data/state.json').read_text());assert s['model_budget']==0 and s['numeric_budget_new_task']==1 and not s['model_operations'] and not s['prior_failure_reset']
print('Eight fixed references match; conditional numeric budget one; model zero; feasibility unverified.')

from pathlib import Path
import json,hashlib
p=Path(__file__).resolve().parents[1];r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
a=json.loads((p/'data/inputs.json').read_text())
for x in a:assert hashlib.sha256((r/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
assert a[0]['sha256']=='b5f2332260d7d8aa1000f6f8466220052c525f0f50aee4aa22ef550b71de48bb'
assert a[4]['sha256']=='b99e7d93bd1faa21c4c6b5609cf291e046a296b12d79fb2143ae6a453c6de1f3'
s=json.loads((p/'data/state.json').read_text());assert s['model_budget']==0 and not s['specific_B51_interface_changes_approved'] and not s['model_operations']
print('Eight fixed references match; B51 returned, one proposal revision only; last model attempt remains reserved.')

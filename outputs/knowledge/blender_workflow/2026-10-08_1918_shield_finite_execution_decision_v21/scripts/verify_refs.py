from pathlib import Path
import json, hashlib
p=Path(__file__).resolve().parents[1]
r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
refs=json.loads((p/'data/inputs.json').read_text())
for a in refs:
    assert hashlib.sha256((r/a['path']).read_bytes()).hexdigest()==a['sha256'], a['path']
expected={'data/fixed_handoff.json':'142ca7547f235a4ee52711ceed3a42f95338680251bc91710983dad22f9a8d3d','reports/INDEPENDENT_TESTABILITY_REVIEW.md':'cb60b289e535565c1383c0e67a54debbac330986c5aa1d2237f85c8f1ca82ed1'}
for suffix, sha in expected.items():
    assert any(a['path'].endswith(suffix) and a['sha256']==sha for a in refs)
s=json.loads((p/'data/state.json').read_text())
assert s['model_budget']==0 and not s['model_operations'] and s['numeric_execution_budget_new_task']==1
print('8 fixed references verified; one future numerical task, zero model budget; no geometry feasibility claimed.')

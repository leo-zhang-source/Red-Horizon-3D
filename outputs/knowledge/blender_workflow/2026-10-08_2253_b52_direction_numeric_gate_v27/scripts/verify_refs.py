from pathlib import Path
import hashlib,json
p=Path(__file__).resolve().parents[1];r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
a=json.loads((p/'data/inputs.json').read_text())
for x in a:assert hashlib.sha256((r/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
assert a[0]['sha256']=='64b4cca63bc8dd660cfceae9dff2925411d3a9fa6d9cbe7de614c6ba277e200d'
assert a[6]['sha256']=='36a8e2b8fd07f33d6602d0dda465c6cb176af12a6c6fa34833745de9327071be'
s=json.loads((p/'data/state.json').read_text());assert s['model_budget']==0 and s['numeric_budget_new_task']==1 and not s['model_operations']
print('Nine fixed inputs verified; one source/area numeric gate, model budget zero.')

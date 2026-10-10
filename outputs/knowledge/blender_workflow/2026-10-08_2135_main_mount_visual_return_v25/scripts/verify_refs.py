from pathlib import Path
import json,hashlib
p=Path(__file__).resolve().parents[1];r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
a=json.loads((p/'data/inputs.json').read_text())
for x in a:assert hashlib.sha256((r/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
assert a[0]['sha256']=='b18fa3be0cd35ae9ba798864e8c3af0d71597a95caf440f8eae80fcdafa2a621'
s=json.loads((p/'data/state.json').read_text());assert s['A_support_visual']=='failed' and s['model_budget']==0 and s['C_visual']=='pending'
print('Nine fixed visual references match; A visual return only, C separate, zero model writes.')

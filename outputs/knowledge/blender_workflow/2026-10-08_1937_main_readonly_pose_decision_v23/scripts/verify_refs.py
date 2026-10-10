from pathlib import Path
import json,hashlib
p=Path(__file__).resolve().parents[1];r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
a=json.loads((p/'data/inputs.json').read_text())
for x in a:assert hashlib.sha256((r/x['path']).read_bytes()).hexdigest()==x['sha256'],x['path']
assert a[0]['sha256']=='39fae843d70ee7b9f03a62f9765ac79f00592370ced0b49bf9181d89eb9030a8'
assert a[1]['sha256']=='f2b43662e354330200de68c2fb91a0421ba1d7cb02bfa22f17e9823eb7810581'
assert a[3]['sha256']=='fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a'
s=json.loads((p/'data/state.json').read_text());assert s['model_budget']==0 and s['P02_used']==2 and s['reserved_not_authorized']==1 and not s['model_operations']
print('Five references verified; readonly pose method only; correction3 remains unauthorized.')

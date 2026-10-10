from pathlib import Path
import json,hashlib
p=Path(__file__).resolve().parents[1];r=next(x for x in p.parents if (x/'AGENTS.md').is_file())
a=json.loads((p/'data/inputs.json').read_text())
for x in a: assert hashlib.sha256((r/x['path']).read_bytes()).hexdigest()==x['sha256'], x['path']
assert a[0]['sha256']=='805ba8a293c86fcc28f9e0ae4ceaf8f72603a6bbcfbb605fdd1eec9b792eeca0'
assert a[4]['sha256']=='fdd7299bd0f6db63ad80cac0d4c8c87657a7bac2b3738cc4145fdc84b9eac41a'
s=json.loads((p/'data/state.json').read_text());assert s['used_before_build']==2 and s['allowed_builds']==1 and not s['threshold_changed'] and not s['model_operations']
print('Six fixed references match; last bounded correction authorized; no model writes or acceptance.')

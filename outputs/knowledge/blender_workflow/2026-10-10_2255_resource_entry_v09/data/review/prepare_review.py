from pathlib import Path
import json,sys
B=Path(__file__).resolve().parents[2];ROOT=next(x for x in B.parents if (x/'AGENTS.md').exists());OLD=ROOT/'outputs/knowledge/blender_workflow/2026-10-10_1520_resource_entry_v08'
r=B/'data/review'
s=(OLD/'data/review/check_transition.py').read_text().replace('P51','P52')
s=s.replace("out = {'phase'", "ledger_path=ROOT/'config/resource_runtime/ledger.json'\nledger=load(ledger_path)\nck('empty canonical slots and operations', not ledger['operations'] and all(v is None for v in ledger['slots'].values()))\nck('canonical source binding',ledger['backend_sha256']==(load(B/'backups/resource_runtime/ledger.json')['backend_sha256'] if a.phase=='baseline' else frozen['resource_runtime.py']))\nfor rel,digest in activation['prior_canonical_manifest'].items():\n    if rel not in ('ledger.json','journal.lock'):ck('old canonical receipt retained '+rel,sha(ROOT/'config/resource_runtime'/rel)==digest)\nout = {'phase'")
s=s.replace('print(json.dumps(out))',"print(json.dumps({'phase':a.phase,'passed':out['passed'],'failures':failures,'elapsed_s':out['elapsed_s']}))")
(r/'check_transition.py').write_text(s)
spec=json.loads((OLD/'data/review/rollback_spec.json').read_text().replace(str(OLD),str(B)).replace('P51','P52'))
spec['canonical_migration']='root gate: empty confirmed ledger only; preserve prior operations; source binding migration receipt; never initialize/reset'
(r/'rollback_spec.json').write_text(json.dumps(spec,indent=2)+'\n')

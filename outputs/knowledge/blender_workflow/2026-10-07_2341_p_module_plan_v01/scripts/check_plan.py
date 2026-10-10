from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();checks=[]
def ck(n,v):checks.append({'check':n,'passed':bool(v)})
i=json.loads((R/'data/inputs.json').read_text()); refs=[i['baseline'],i['design_brief']]+i['design_references']+i['candidate_inventory']+i['fixed_B_handoff']
for x in refs:ck(x['path'],sha(ROOT/x['path'])==x['sha256'])
m=json.loads((R/'data/module_ownership.json').read_text());ids=[o['id'] for a in m['candidate_objects'].values() for o in a];ck('module ownership disjoint',len(ids)==len(set(ids)));ck('three real module scopes',len(m['candidate_objects'])==3 and all(m['candidate_objects'].values()));ck('20 RCS protected',len([x for x in m['protected_ids'] if x.startswith('ext.rcs.')])==20);ck('mounts protected',all(x in m['protected_ids'] for x in ['laser.mount','weapon.0.mount','weapon.1.mount']));ck('R3 manifest matches freeze',sha(ROOT/m['source_manifest']['path'])==m['source_manifest']['sha256'])
for x in json.loads((R/'data/plan_release.json').read_text())['files']:ck('release '+x['path'],sha(ROOT/x['path'])==x['sha256'])
out={'passed':all(x['passed'] for x in checks),'checks':checks,'scope':'planning and source integrity only; no model quality approval'};(R/'data/plan_checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'passed':out['passed'],'checks':len(checks)}));raise SystemExit(0 if out['passed'] else 1)

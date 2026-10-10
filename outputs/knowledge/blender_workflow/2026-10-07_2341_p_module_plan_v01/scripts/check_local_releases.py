from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
def ok(ref):
    p=ROOT/ref['path'];assert p.is_file(),str(p)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==ref['sha256'],str(p)
c=json.loads((ROOT/'config/blender_workflow_control.json').read_text())
release=json.loads((R/'data/plan_release.json').read_text())
for ref in release['files']:ok(ref)
ok(release['A_review'])
inputs=json.loads((R/'data/inputs.json').read_text())
rows=json.loads((R/'data/local_task_drafts.json').read_text())
count=10
for row in rows:
    if row['status']!='released':continue
    a=c['planning_assignments'][row['id']]
    assert a['status']=='released' and a['B_thread_id']==row['B']
    assert a['output_root']==row['output_root'] and (ROOT/a['output_root']).is_dir()
    assert a['planning_contract'] in c['approved_planning_contracts']
    ok(a['planning_contract']);ok(a['design_contract']);ok(a['C_review_ref'])
    assert a['module_ids']==row['module_ids'] and len(set(a['module_ids']))==len(a['module_ids'])
    assert a['project_phase']=='blockout' and a['write_scope']=='isolated_module'
    assert a['operations']==['module','inspect','check','render']
    count+=9
result={'status':'passed','checks':count,'scope':'frozen P01-r1 plus released bounded task metadata; no Blender execution/model validation'}
(R/'data/local_release_check.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

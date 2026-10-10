from pathlib import Path
import hashlib,json
R=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file()); B=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return json.loads(p.read_text())
d=load(B/'data/dispatch.json');p=load(B/'data/proposed_changes.json');old=load(R/p['source_parameters'])
items=[d['contract']]+d['inputs'];checks=[]
for x in items:
 assert sha(R/x['path'])==x['sha256'],x['path']
checks.append('26 contract/input SHA bindings unchanged')
for c in p['changes']:
 field=c['field'].split('.');v=old
 for f in field:v=v[f]
 assert v==c['before'],c['id']
checks.append('all 5 changed IDs carry exact frozen B34 before fields')
assert len({c['id'] for c in p['changes']})==5
assert len(p['unchanged']['body_ids'])==9
assert p['unchanged']['foundation_partial_contact_fraction_min']==.55
assert p['unchanged']['interface_area_tolerance_fraction']==.01
assert p['unchanged']['new_ids']==p['unchanged']['removed_ids']==[]
assert len(p['changes'][-1]['after'])==9
for n in ['SPEC','PLAN','PROPOSAL','DIAGRAM_REVIEW']:assert (B/'reports'/f'{n}.md').stat().st_size>300
for n in ['side_plan','low_aft_plan']:
 assert (B/'renders/preview'/f'{n}.png').read_bytes()[:8]==b'\x89PNG\r\n\x1a\n'
 s=(B/'renders/preview'/f'{n}.svg').read_text();assert '2D PLANNING' in s and '1800' in s and '950' in s
checks.append('required reports, precise changes, same-scale labelled 2D diagrams present')
assert not list(B.rglob('*.blend')) and not list(B.rglob('*.glb'))
checks.append('no model/export artifact in proposal batch; no actual geometry pass claimed')
s=load(B/'data/state.json');s['programmatic_status']='document/schema and 26 input SHA audit passed; no actual geometry validation';s['visual_status']='B viewed both final 2D diagrams; B38 V1 fail still effective; B51 design acceptance pending';s['next']='P register/freeze handoff then C technical consistency and A design/budget review';(B/'data/state.json').write_text(json.dumps(s,ensure_ascii=False,indent=2)+'\n')
result={'status':'document_only_pass','checks':checks,'input_binding_count':len(items),'new_actual_geometry_checks':0,'Blender':0,'model':0,'model_render':0}
(B/'data/document_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))

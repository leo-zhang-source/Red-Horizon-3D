from pathlib import Path
import json,hashlib,struct
R=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file());B=Path(__file__).resolve().parents[1]
L=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=L(B/'data/dispatch.json');i=L(B/'data/inputs.json');p=L(B/'data/proposed_parameters.json');v=L(B/'data/evidence_invalidation.json')
refs=[i['contract'],i['A_decision']]+i['inputs']+i['additional_inputs'];unique={}
for x in refs:
 assert unique.get(x['path'],x['sha256'])==x['sha256'];unique[x['path']]=x['sha256'];assert sha(R/x['path'])==x['sha256'],x['path']
s=L(R/v['original_scope']['path']);ids=set(d['scope_ids'])
assert set(p['scope_ids'])==ids and len(ids)==5
assert v['original_licenses']==s['licenses'] and len(s['licenses'])==10
indexes={r['source_index_0based'] for r in v['invalidated_old_rows']};other={r['source_index_0based'] for r in v['conditional_rows']}
assert len(indexes)==95 and len(other)==136 and indexes.isdisjoint(other) and indexes|other==set(range(231))
for r in v['invalidated_old_rows']:
 row=s['pair_proofs'][r['source_index_0based']];assert row['pair']==r['pair'];assert set(row['pair'])&ids
for r in v['conditional_rows']:assert not set(r['pair'])&ids
old34=L(R/'outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data/proposed_parameters.json')
assert p['old_B34']=={k:old34[k] for k in ['foundation','yaw_frame','yokes']}
assert p['old_B34_seat']=={k:w for k,w in old34['fixed_seat'].items() if k!='load_domain'}
assert p['unchanged']['body_ids']==old34['body_ids'] and len(p['unchanged']['body_ids'])==9
assert p['unchanged']['yoke_contact_patches']==old34['yokes']['contact_patches']
assert p['constants']['seat_actual_thickness_cap']==22.142 and p['constants']['frame_z']==[84.5,87.5]
t=L(B/'data/interface_targets.json');old43=L(R/i['additional_inputs'][0]['path']);assert len(t['old_B43_rows'])==len(old43['checks'])
for a,b in zip(t['old_B43_rows'],old43['checks']):
 for k,w in a.items():assert b[k]==w
assert t['changed_seat_foundation']['proposed_relative_tolerance']==.01 and t['changed_seat_foundation']['XY_fraction_min']==.55
seen=[]
for n in ['side_integrated_plan','low_aft_integrated_plan']:
 q=B/'renders/preview'/f'{n}.png';b=q.read_bytes();assert b[:8]==b'\x89PNG\r\n\x1a\n';width,height=struct.unpack('>II',b[16:24]);assert (width,height)==(2400,1100)
 svg=(q.with_suffix('.svg')).read_text();assert '2D PLANNING' in svg and 'all panels 3 px per m' in svg and 'fill-opacity' not in svg
 seen.append({'path':str(q.relative_to(R)),'sha256':sha(q),'dimensions':[width,height],'B_viewed':True,'visual_acceptance':False})
assert not any(B.rglob('*.blend')) and not any(B.rglob('*.glb'))
m=L(B/'data/scene_manifest.json');original='outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38/data/scene_manifest.json';actual=L(R/original)
m['source_manifest_sha256']=sha(R/original)
m['object_plan_entries']=[{'id':n,'old_parent':actual['owned_objects'][n].get('parent'),'geometry_change_proposed':n in ids,'matrix_policy':'exact frozen original matrix; no rest placement change','entry_source':original+'#owned_objects/'+n} for n in actual['owned_objects']]
(B/'data/scene_manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
state=L(B/'data/state.json');state.update(stage='fixed 2D proposal pending P/C/A',programmatic='document/schema/input SHA and 95/136 ledger passed; no new actual geometry validation',visual='B viewed both final opaque 2D plates; design acceptance pending, actual visibility unverified',source_candidate=next(x for x in d['inputs'] if x['path'].endswith('.blend')),next='freeze to P; P register; C technical/image review; A shape/air/Aplan decision')
(B/'data/state.json').write_text(json.dumps(state,ensure_ascii=False,indent=2)+'\n')
result={'status':'document_only_pass','unique_input_bindings':len(unique),'old_proofs_invalidated':95,'old_proofs_conditional':136,'unchanged_licenses':10,'changed_ids':sorted(ids),'all_B43_reference_rows_preserved':len(old43['checks']),'new_actual_geometry_checks':0,'model':0,'Blender':0,'model_render':0,'viewed_diagrams':seen,'limits':'not formula feasibility, candidate generation, Aplan evaluation, physical contact, visibility or design approval'}
(B/'data/document_audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(result,ensure_ascii=False))

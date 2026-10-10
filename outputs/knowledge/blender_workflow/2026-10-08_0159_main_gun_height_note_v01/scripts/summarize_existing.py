from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
SRC=ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0056_main_gun_seating_v21';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads((SRC/'data/check_l0.json').read_text());fixed=json.loads((SRC/'data/fixed_handoff.json').read_text())
assert sha(ROOT/fixed['candidate']['path'])==fixed['candidate']['sha256']
refs=['data/check_l0.json','data/yaw_sweep_l0.json','data/scene_manifest_l0.json','data/fixed_handoff.json','scripts/build_support.py','reports/L0_VISUAL_REVIEW.md','reports/SPEC.md']
inputs=[{'path':str((SRC/p).relative_to(ROOT)),'sha256':sha(SRC/p)} for p in refs]
for p in refs:
 if p in fixed['files']:assert sha(SRC/p)==fixed['files'][p]
s=d['contacts']['samples'];groups={'entire_pad':s,'near_center_abs_x_lt35_abs_yplus786_lt20':[v for v in s if abs(v['point'][0])<35 and abs(v['point'][1]+786)<20],'aft_y_lt_minus795':[v for v in s if v['point'][1]<-795],'fore_y_gt_minus775':[v for v in s if v['point'][1]>-775]}
stats={k:{'count':len(v),'roof_z_min':min(a['roof_hit'][2] for a in v),'roof_z_max':max(a['roof_hit'][2] for a in v)} for k,v in groups.items()}
nearest=min(s,key=lambda a:a['point'][0]**2+(a['point'][1]+786)**2)
facts={'source':'Existing frozen l0 actual check data only; no Blender invocation','source_samples':stats,'closest_existing_sample_to_yaw_xy':nearest,'module_bounds':d['module_bounds'],'sampled_moving_envelope':d['moving_sample_envelope'],'roots_actual':d['roots'],'sampled_contact_gaps':{k:d['contacts'][k] for k in ['sample_count','min','max']},'actual_sections':d['actual_sections'],'actual_load_connections':d['new_load_connections'],'limits':['source sample extrema are not continuous source extrema','module envelope includes several parts and is not a per-part clearance','moving envelope aggregates 25 poses and is not a swept solid','no new minimum clearance measurement or permissible lowering amount']}
(RUN/'data/inputs.json').write_text(json.dumps(inputs,indent=2));(RUN/'data/existing_measurements.json').write_text(json.dumps(facts,indent=2));print(json.dumps(facts,indent=2))

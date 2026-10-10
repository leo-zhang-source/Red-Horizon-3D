from pathlib import Path
import json
RUN=Path(__file__).resolve().parents[1]
files=['check_motion_actual','check_exact_source_coverage','check_interfaces','check_external_samples','continuous_envelope','containment_check','frame_source_exact','source_motion_conservative','check_entry_clearance']
outputs=['motion_internal_actual','exact_source_coverage','interfaces_actual','full_context_preflight','continuous_envelope','containment_check','frame_source_exact','source_motion_conservative','entry_clearance_actual']
for name in files:
 s=(RUN/'scripts'/(name+'.py')).read_text();s='from strict_json_schema import encode_json\n'+s;s=s.replace('json.dumps(', 'encode_json(')
 for out in outputs:s=s.replace(out+'.json',out+'_schema2.json')
 target=RUN/'scripts'/(name+'_schema2.py');assert not target.exists();target.write_text(s)
s=(RUN/'scripts/run_actual_checks.py').read_text();s=s.replace('registration_actual_checks.json','registration_actual_checks_schema2.json').replace('actual_check_sequence_started.json','actual_check_sequence_started_schema2.json').replace('actual_check_sequence.json','actual_check_sequence_schema2.json');s=s.replace("'check_self_intersections.py',",'')
for name in files:s=s.replace(name+'.py',name+'_schema2.py')
for out in outputs:s=s.replace(out+'.json',out+'_schema2.json')
s=s.replace("'numeric_%02d_'","'numeric_schema2_%02d_'").replace("'all10_completed':len(results)==10","'all9_remaining_completed':len(results)==9").replace('All10 bounded read-only stages finished','Remaining9 bounded read-only stages finished; prior13support self-check unchanged')
s=s.replace("steps=['check_motion", "prior_self=json.loads((RUN/'data/self_intersections.json').read_text());assert prior_self['all13_checked'] and prior_self['failed_objects']==0\nsteps=['check_motion")
assert not (RUN/'scripts/run_actual_checks_schema2.py').exists();(RUN/'scripts/run_actual_checks_schema2.py').write_text(s)
(RUN/'data/schema2_copy_map.json').write_text(json.dumps({'scripts':files,'outputs':outputs,'supervisor':'run_actual_checks_schema2.py'},indent=2));print('Prepared9 stage copies and supervisor; originals unchanged')

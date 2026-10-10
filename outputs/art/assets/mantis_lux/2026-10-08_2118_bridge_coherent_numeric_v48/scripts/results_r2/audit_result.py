"""Read-only result byte/JSON/receipt audit; no geometry predicates or reconstruction."""
from pathlib import Path
from collections import Counter
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
B=next(p for p in Path(__file__).resolve().parents if (p/'data/dispatch.json').is_file())
R=B/'workfiles/registration_r2'
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
 return h.hexdigest()
def read(p):return json.loads(p.read_text())
def main():
 reg=read(R/'data/registration_request.json');n=read(R/'data/numeric_result.json');w=read(R/'data/worker_finalization.json');s=read(R/'data/supervisor_result.json');f=read(R/'data/supervisor_finished.json');marker=read(B/'data/execution_started.json')
 refs=reg['inputs']+reg['scripts']+reg['scope_records']+reg['runtime_dependencies']
 for ref in refs:
  p=Path(ref['path']) if ref.get('absolute') else ROOT/ref['path'];assert sha(p)==ref['sha256'],ref['path']
 assert marker['registration_sha256']==w['registration_sha256']==f['registration_sha256']==sha(R/'data/registration_request.json')
 assert w['numeric_result_sha256']==sha(R/'data/numeric_result.json')
 assert f['supervisor_result_sha256']==sha(R/'data/supervisor_result.json')
 assert n['numeric_executions']==1 and n['model_executions']==0
 assert n['first_failure']['category']=='RESOURCE_STOP' and n['first_failure']['code']=='evidence_size_limit'
 assert s['worker_exit_code']==1 and s['status']=='not_completed' and w['status']=='worker_failed'
 assert not s['input_mismatches_before'] and not s['input_mismatches_after']
 assert set(n['completed'])|set(n['unperformed'])==set(reg['worker_required_stages'])
 assert not (set(n['completed'])&set(n['unperformed']))
 blocks={};fields=['authoritative_inputs','input_path','input_sha256','json_pointer','status','left','right'];field_bytes=Counter();distinct={k:set() for k in fields[:5]};kinds=Counter();max_line=0
 for name,block in n['blocks'].items():
  p=R/block['path'];assert p.stat().st_size==block['bytes'] and sha(p)==block['sha256'],name
  count=0;last_newline=True
  with p.open('rb') as src:
   for line in src:
    count+=1;last_newline=line.endswith(b'\n');row=json.loads(line)
    if name=='parameter_segment_pair_coverage':
     max_line=max(max_line,len(line));kinds[row.get('kind','unspecified')]+=1
     for key in fields:
      if key in row:
       payload=json.dumps(row[key],separators=(',',':'),ensure_ascii=True).encode();field_bytes[key]+=len(key.encode())+3+len(payload)
       if key in distinct:distinct[key].add(hashlib.sha256(payload).hexdigest())
  assert count==block['records'] and last_newline,name
  blocks[name]={'bytes':block['bytes'],'records':count,'sha256':block['sha256'],'complete_JSONL_rows':True}
 samples=[]
 with (R/'data/resource_samples.jsonl').open() as src:
  for line in src:samples.append(json.loads(line))
 observed=[x['rss_tree_bytes'] for x in samples if x['child_observed']]
 assert len(samples)==s['samples'] and max(observed)==s['sampled_peak_tree_rss_bytes']
 failed=n['blocks']['parameter_segment_pair_coverage'];envelope=sum(field_bytes[k] for k in fields[:5]);audit={'status':'read_only_integrity_passed_geometry_not_rechecked','registration_references_verified':len(refs),'receipt_hash_chain_valid':True,'execution_marker_matches':True,'numeric_executions':1,'model_executions':0,'registered_source_and_code_changed':False,'first_failure':n['first_failure'],'completed':n['completed'],'unperformed':n['unperformed'],'blocks':blocks,'resource':{'worker_lifetime_upper_bound_same_supervisor_clock_seconds':s['completion_gate']['worker_observed_elapsed_seconds'],'supervisor_post_result_save_seconds':f['post_result_save_elapsed_seconds'],'sampled_peak_tree_rss_bytes':max(observed),'sample_count':len(samples),'sample_interval_seconds':s['rss_poll_seconds'],'worker_cross_process_receipt_elapsed_not_accepted_as_independent_bound':True},'capacity_analysis':{'table':'parameter_segment_pair_coverage','persisted_records':failed['records'],'reserved_attempt_count':n['counters']['pair_output_parameter_segment_pair_coverage'],'file_bytes':failed['bytes'],'file_limit_bytes':reg['current_limits']['file_bytes'],'unused_bytes_at_stop':reg['current_limits']['file_bytes']-failed['bytes'],'all_evidence_bytes':sum(v['bytes'] for v in blocks.values()),'maximum_complete_line_bytes':max_line,'record_kinds':dict(kinds),'reencoded_key_value_bytes_excluding_commas':dict(field_bytes),'distinct_value_counts_for_repeated_fields':{k:len(v) for k,v in distinct.items()},'five_repeated_envelope_fields_bytes_excluding_commas':envelope,'envelope_fraction_of_actual_file':envelope/failed['bytes'],'interpretation':'Read-only serialized-size accounting; repeated field payload dominates according to these measured counts. No evidence removed, compacted or rewritten. Pair coverage is a prefix, not a completed proof.'},'clock_documentation':{'url':'https://docs.python.org/3/library/time.html#time.monotonic','registered_runtime':'macOS CPython 3.9.6','finding':'Cross-process common monotonic clock on macOS is documented from 3.10; worker subtraction using a supervisor-origin value is not accepted here. Supervisor own-process lifetime observation remains valid.','new_clock_probe_executed':False},'automatic_retry':False}
 (B/'data/result_integrity_r2.json').write_text(json.dumps(audit,indent=2)+'\n')
 print(json.dumps({'status':audit['status'],'execution_bindings_verified':len(refs),'blocks_verified':len(blocks),'capacity_analysis':audit['capacity_analysis'],'production_executions':1,'additional_geometry_executions':0},indent=2))
if __name__=='__main__':main()

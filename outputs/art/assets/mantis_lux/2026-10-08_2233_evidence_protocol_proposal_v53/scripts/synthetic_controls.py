"""Literal toy fixtures and bounded file faults only. No production data is opened."""
from pathlib import Path
import sys, os, json, hashlib, copy
from fractions import Fraction
import protocol_prototype as p
B=Path(__file__).resolve().parents[1]
ROOT=next(x for x in B.parents if (x/'AGENTS.md').is_file())
OUT=B/'data/synthetic/attempt2'
OUT.mkdir(exist_ok=False)

# Imports are complete. Deny access outside this batch for all fixture execution.
opened=[]
def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
        path=Path(os.fsdecode(args[0])).resolve()
        if B not in path.parents and path!=B: raise RuntimeError('outside_B53_open_denied:'+str(path))
        opened.append(str(path.relative_to(B)))
    if event in ('subprocess.Popen','os.system'): raise RuntimeError('subprocess_denied')
sys.addaudithook(audit)
checks=[]
def good(name,fn):
    value=fn(); checks.append(dict(name=name,passed=True,kind='positive')); return value
def bad(name,fn,code=None):
    try: fn()
    except (p.Reject,FileExistsError) as e:
        if code is not None: assert str(e)==code,(name,str(e),code)
        checks.append(dict(name=name,passed=True,kind='negative',observed=str(e))); return
    raise AssertionError('unexpected_accept:'+name)

constants={'authoritative_inputs':[{'path':'synthetic/input.json','sha256':'a'*64,'json_pointer':''}],
           'input_path':'synthetic/input.json','input_sha256':'a'*64,'json_pointer':'',
           'status':'numeric_evidence_pending_independent_review'}
desc=p.descriptor('toy_pairs',constants,'b'*64,'c'*64)
rows=[{'id':'p','kind':'split_left','left':[0,1],'right':[0,1],'children':['p0','p1']},
      {'id':'p0','kind':'split_right','left':[0],'right':[0,1],'children':['p00','p01']},
      {'id':'p00','kind':'self_diagonal_or_reversed','left':[0],'right':[0]},
      {'id':'p01','kind':'excluded','left':[0],'right':[1],'witness':{'toy_max_left':0,'toy_min_right':1}},
      {'id':'p1','kind':'split_right','left':[1],'right':[0,1],'children':['p10','p11']},
      {'id':'p10','kind':'self_diagonal_or_reversed','left':[1],'right':[0]},
      {'id':'p11','kind':'self_diagonal_or_reversed','left':[1],'right':[1]}]
good('complete_tree',lambda:p.validate_toy_tree(rows,[0,1],[0,1]))
good('explicit_incomplete_frontier',lambda: p.require(p.validate_toy_tree(rows[:3],[0,1],[0,1],complete=False)==['p01','p1'],'frontier'))
bad('missing_last_child',lambda:p.validate_toy_tree(rows[:-1],[0,1],[0,1]),'incomplete_tree')
bad('duplicate_tree_id',lambda:p.validate_toy_tree(rows+[rows[-1]],[0,1],[0,1]),'duplicate_tree_id')
def mutate(index,key,value):
    result=copy.deepcopy(rows);result[index][key]=value;return result
bad('orphan_tree_path',lambda:p.validate_toy_tree(mutate(2,'id','p99'),[0,1],[0,1]))
bad('changed_left',lambda:p.validate_toy_tree(mutate(1,'left',[1]),[0,1],[0,1]),'wrong_left_right')
bad('changed_right',lambda:p.validate_toy_tree(mutate(1,'right',[1,0]),[0,1],[0,1]),'wrong_left_right')
bad('missing_declared_child',lambda:p.validate_toy_tree(mutate(0,'children',['p0']),[0,1],[0,1]))
bad('wrong_split_class',lambda:p.validate_toy_tree(mutate(0,'kind','split_right'),[0,1],[0,1]))
bad('wrong_leaf_class',lambda:p.validate_toy_tree(mutate(3,'kind','self_diagonal_or_reversed'),[0,1],[0,1]))
bad('wrong_exclusion_witness',lambda:p.validate_toy_tree(mutate(3,'witness',{'toy_max_left':2,'toy_min_right':1}),[0,1],[0,1]))
leaf={'id':'p','left':[2],'right':[2],'kind':'tested','witness':{'toy_sum':4}}
good('tested_toy_witness',lambda:p.validate_toy_tree([leaf],[2],[2],self_pairs=False))
bad('wrong_tested_witness',lambda:p.validate_toy_tree([dict(leaf,witness={'toy_sum':5})],[2],[2],self_pairs=False))

previous='0'*64; wire=[]; legacy=[]
for i,r in enumerate(rows,1):
    old=dict(r,**constants);old['derived_from']=['literal:0','literal:1'];legacy.append(old)
    raw=p.envelope(i,'scope.1',old,desc,previous)
    decoded,expanded=p.expand(raw,desc,i,previous); assert expanded==old
    wire.append(raw); previous=decoded['sha256']
good('all_legacy_fields_round_trip',lambda: p.require(len(wire)==7,'count'))
(OUT/'descriptor.json').write_bytes(p.canonical(desc[0])+b'\n')
(OUT/'toy_pairs.jsonl').write_bytes(b''.join(wire))
(OUT/'legacy_fixture.json').write_bytes(p.canonical(legacy)+b'\n')
bad('missing_meta_reference',lambda:p.expand(wire[0].replace(b'"meta":',b'"other":'),desc,1,'0'*64))
bad('changed_descriptor',lambda:p.expand(wire[0],(dict(desc[0],logical_table='other'),desc[1]),1,'0'*64))
bad('wrong_row_sequence',lambda:p.expand(wire[0],desc,2,'0'*64))
bad('wrong_previous_digest',lambda:p.expand(wire[1],desc,2,'f'*64))
bad('truncated_row',lambda:p.expand(wire[0][:-1],desc,1,'0'*64),'truncated_row')
bad('nonconstant_binding',lambda:p.envelope(1,'scope.1',dict(legacy[0],status='complete'),desc,'0'*64),'nonconstant_binding')
bad('duplicate_json_key',lambda:p.expand(b'{"seq":1,"seq":2}\n',desc,1,'0'*64),'duplicate_json_key')
bad('tampered_row_payload',lambda:p.expand(wire[0].replace(b'split_left',b'split_riht'),desc,1,'0'*64),'row_digest')
good('2048_bit_rational',lambda:p.typed(Fraction((1<<2048)-1,1)))
bad('2049_bit_rational',lambda:p.typed(Fraction(1<<2048,1)),'fraction_bits')
bad('2049_bit_integer',lambda:p.typed(1<<2048),'integer_bits')
bad('escaped_string_limit',lambda:p.typed('\x00'*30,budget=100))
bad('long_array_scaled_limit',lambda:p.typed([0]*51,budget=100),'array_length_capacity')
bad('reserved_rational_tag_collision',lambda:p.typed({'$q':['1','2']}))
good('fraction_and_negative_zero_roundtrip',lambda:p.require(p.untyped(p.typed([Fraction(-3,7),-0.0]))[1].hex()==(-0.0).hex(),'negative_zero'))
bad('nonfinite_float',lambda:p.typed(float('nan')),'nonfinite')

def ledger():
    x=p.Ledger(100,180,10,50,4);x.open_table('t',10);return x
x=ledger();x.preallocate('t',50);x.commit(50);x.preallocate('t',40);x.commit(40)
good('exact_table_budget',lambda:p.require(x.complete() and x.tables['t']['reserved']==100,'boundary'))
bad('one_byte_table_overflow',lambda:x.preallocate('t',1),'logical_table_capacity')
good('rejected_reservation_not_committed',lambda:p.require(x.tables['t']['committed_rows']==2 and x.attempts==3,'counters'))
bad('cannot_continue_after_capacity_stop',lambda:x.preallocate('t',1),'ledger_stopped')
bad('single_record_capacity_scaled',lambda:ledger().preallocate('t',51),'single_record_capacity')
x=ledger();x.total_limit=169;x.open_table('u',10);x.preallocate('t',50);x.commit(50);x.preallocate('u',50);x.commit(50)
bad('global_budget_across_logical_tables',lambda:x.preallocate('t',40),'total_capacity')
x=ledger();bad('duplicate_logical_table_cannot_shard',lambda:x.open_table('t',10),'duplicate_logical_table')
x=ledger();x.preallocate('t',20);bad('partial_write_not_commit',lambda:x.commit(10,False),'partial_or_over_budget_write')
good('partial_write_preserves_reserved_not_complete',lambda:p.require(not x.complete() and x.tables['t']['committed_rows']==0 and x.pending is not None,'partial'))
x=ledger()
for i in range(4):x.preallocate('t',1);x.commit(1)
bad('count_limit_before_fifth_row',lambda:x.preallocate('t',1),'row_count_capacity')
# Preserve an actual incomplete tail without pretending it is committed.
(OUT/'partial_tail.bin').write_bytes(wire[0]+wire[1][:19])
good('actual_incomplete_tail_retained',lambda:p.require((OUT/'partial_tail.bin').read_bytes().splitlines(keepends=True)[0]==wire[0],'prefix'))

marker={'task':'toy','registration':'r','authorization':'a','input_sha':'i','scripts_sha':'s','runtime_sha':'v','invocation':'one'}
receipt=dict(marker,marker_sha=p.sha(p.canonical(marker)),prepared=True,hashes_valid=True)
obs=dict(receipt,same_process_clock=True,exit_code=0,all_stages=True,first_failure=None,
         monitor_error=False,descendants_alive=False,inputs_unchanged=True,
         worker_lifetime=1680,supervisor_lifetime=1740,overall_lifetime=1800)
def gate(o=obs,r=receipt,m=marker):return p.state_gate('r','a',m,r,o,{'authorization':'not_issued','numeric_used':0})
good('exact_deadlines_with_stale_cache',lambda:p.require(gate()=='complete_pending_C_spent_no_restart','gate'))
for field,value in [('worker_lifetime',1680.0001),('supervisor_lifetime',1740.0001),('overall_lifetime',1800.0001),
                    ('worker_lifetime',float('nan')),('overall_lifetime',-1),('same_process_clock',False),
                    ('exit_code',1),('hashes_valid',False),('all_stages',False),('first_failure','capacity'),
                    ('monitor_error',True),('descendants_alive',True),('inputs_unchanged',False),
                    ('registration','other'),('runtime_sha','other'),('invocation','second')]:
    good('reject_terminal_'+field+'_'+str(value),lambda f=field,v=value:p.require(not gate(dict(obs,**{f:v})).startswith('complete_'),'false_success'))
for missing in ['first_failure','overall_lifetime','marker_sha']:
    test=dict(obs);test.pop(missing)
    good('missing_terminal_'+missing,lambda test=test:p.require(not gate(test).startswith('complete_'),'missing'))
good('missing_receipt_spent',lambda:p.require(gate(r=None)=='incomplete_spent_no_restart','receipt'))
good('missing_marker_denies_restart',lambda:p.require(gate(m=None)=='unissued_or_missing_marker_not_restart_authority','marker'))
good('marker_conflict_denies_restart',lambda:p.require(gate(m=dict(marker,registration='other'))=='conflict_spent_no_restart','marker'))
mp=OUT/'execution_marker.json'
with mp.open('x') as f:json.dump(marker,f)
bad('actual_exclusive_marker_second_open',lambda:mp.open('x'))
good('same_process_clock_delta',lambda:p.require(p.clock_delta({'domain':'g.1','pid':10,'value':1},{'domain':'g.1','pid':10,'value':4})==3,'clock'))
bad('cross_process_clock_epoch',lambda:p.clock_delta({'domain':'g.1','pid':10,'value':100},{'domain':'w.1','pid':11,'value':105}),'cross_process_clock')
bad('reused_pid_different_domain',lambda:p.clock_delta({'domain':'g.1','pid':10,'value':100},{'domain':'g.2','pid':10,'value':105}),'cross_process_clock')
bad('backwards_clock',lambda:p.clock_delta({'domain':'g.1','pid':10,'value':5},{'domain':'g.1','pid':10,'value':4}),'invalid_clock_delta')
result=dict(mode='synthetic_only',checks=checks,passed=len(checks),failed=0,
            production_files_opened=[],opened_batch_paths=sorted(set(opened)),
            production_imports=[],production_numeric=0,model=0,Blender=0,render=0,
            limitations=['Toy tree witnesses are not production mathematics','Clock labels are injected fixtures, not platform monotonic probes','Production streaming writer, crash recovery and OS cleanup implementation remain future work'])
(B/'data/synthetic_results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ['mode','passed','failed','production_numeric']}))

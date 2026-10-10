"""Independent literal examples for the six definition gaps; no production data."""
from pathlib import Path
import os,sys,json,copy,hashlib
from fractions import Fraction
import definition_model as d
B=Path(__file__).resolve().parents[1];OUT=B/'data/synthetic';OUT.mkdir(exist_ok=False)
opened=[]
def audit(event,args):
 if event=='open' and isinstance(args[0],(str,bytes,os.PathLike)):
  path=Path(os.fsdecode(args[0])).resolve()
  if B not in path.parents:raise RuntimeError('outside_batch_open_denied')
  opened.append(str(path.relative_to(B)))
 if event in ('subprocess.Popen','os.system'):raise RuntimeError('process_creation_denied')
sys.addaudithook(audit)
checks=[]
def good(name,fn):fn();checks.append(dict(name=name,passed=True,expect='accept'))
def bad(name,fn):
 try:fn()
 except (d.Reject,TypeError,ValueError) as e:checks.append(dict(name=name,passed=True,expect='reject',observed=str(e)));return
 raise AssertionError('unexpected_accept:'+name)
# Independent reference: frozen Evidence.encode semantics copied explicitly,
# not calling new projection and not importing old production code.
def old_default(x):
 if isinstance(x,Fraction):return [str(x.numerator),str(x.denominator)]
 if isinstance(x,tuple):return list(x)
 if isinstance(x,set):return sorted(x)
 raise TypeError(type(x).__name__)
def old(x):return json.loads(json.dumps(x,default=old_default,allow_nan=False,separators=(',',':')))
values=[Fraction(1,2),Fraction(-7,11),(1,Fraction(3,4)),{3,1,2},{(2,1),(1,2)},
 {'nested':[{Fraction(1,2),Fraction(3,4)},None,True,1,-0.0]},
 {1:'a',None:'b',False:'c',2.5:'d'}, {'$q':['1','2'],'$f64':'ordinary'},
 ['1','2'],[],{},1,True,0.0,-0.0,'\u0000\U0001f680']
for i,v in enumerate(values):
 good('legacy_projection_roundtrip_'+str(i),lambda v=v:d.need(d.equal(d.untyped(d.typed(d.legacy_projection(v))),old(v)),'not_legacy_equivalent'))
good('C_fraction_counterexample_repaired',lambda:d.need(d.untyped(d.typed(d.legacy_projection({'v':Fraction(1,2)})))=={'v':['1','2']},'fraction'))
good('fraction_and_literal_list_share_legacy_domain',lambda:d.need(d.equal(d.legacy_projection(Fraction(1,2)),d.legacy_projection(['1','2'])),'domain'))
bad('key_projection_collision',lambda:d.legacy_projection({1:'a','1':'b'}))
for name,value in [('frozenset',frozenset({1})),('bytes',b'x'),('complex',1j),('mixed_set',{1,'x'}),('tuple_key',{(1,2):3}),('nan',float('nan')),('infinity',float('inf'))]:
 bad('old_unsupported_'+name,lambda value=value:d.legacy_projection(value))
cycle=[];cycle.append(cycle);bad('cyclic_value',lambda:d.legacy_projection(cycle))
bad('2049_bit_fraction',lambda:d.legacy_projection(Fraction(1<<2048,1)))
good('2048_bit_fraction',lambda:d.legacy_projection(Fraction((1<<2048)-1,1)))
bad('typed_integer_leading_zero',lambda:d.untyped(['int','01']))
bad('typed_duplicate_dict_key',lambda:d.untyped(['dict',[['a',['null']],['a',['null']]]]))
bad('typed_unknown_tag',lambda:d.untyped(['Fraction','1/2']))
bad('typed_bool_is_not_int',lambda:d.untyped(['bool',1]))
good('json_type_sensitive_equality',lambda:d.need(not d.equal(True,1) and not d.equal(-0.0,0.0),'types'))

unsigned=dict(seq=1,scope='a'*64,meta='b'*64,previous='0'*64,payload=d.typed({'id':'x','v':['1','2']}))
r=d.row(unsigned);good('exact_five_unsigned_keys',lambda:d.verify_row(r))
for field in d.UNSIGNED:
 changed=copy.deepcopy(r)
 if field=='seq':changed[field]=2
 elif field=='payload':changed[field]=d.typed({'id':'other'})
 else:changed[field]='f'*64
 bad('tamper_unsigned_'+field,lambda changed=changed:d.verify_row(changed))
bad('hash_must_not_include_itself',lambda:d.row(r))
bad('row_extra_field',lambda:d.verify_row(dict(r,extra=1)))
bad('row_boolean_seq',lambda:d.row(dict(unsigned,seq=True)))

# Primitive literal input stands apart from claimed object/catalog output.
root={'seed':[0,1,2],'bridge_ids':[7,9]}
nodes={
 'sources':(['seed'],lambda s:list(range(len(s)+1))),
 'segments':(['seed'],lambda s:list(s)),
 'patches':(['seed'],lambda s:list(range(len(s)))),
 'faces':(['seed'],lambda s:[{'id':'f'+str(i),'role':('upper','lower','side')[i%3]} for i in s]),
 'maps':(['faces'],lambda fs:[{'face':f['id'],'index':j} for f in fs if f['role']!='side' for j in range(2)]),
 'role_jobs':(['bridge_ids','faces'],lambda bs,fs:[{'key':['original_U',i,role],'pieces':2} for i in bs for role in ('lower','upper')]+[{'key':['completion','q0',role],'pieces':0} for role in ('lower','upper')]+[{'key':['exterior_band','side0',stage],'pieces':1} for stage in ('star','simulated')]+[{'key':['thickness',f['id']],'pieces':1} for f in fs if f['role']=='upper'])}
observed={}
def make(k):
 if k in root:return root[k]
 if k in observed:return observed[k]
 deps,fn=nodes[k];observed[k]=fn(*(make(x) for x in deps));return observed[k]
for k in nodes:make(k)
facts=d.verify_graph(nodes,root,observed);expected=d.expected_scopes(facts)
good('independent_upstream_and_six_scope_rules',lambda:d.verify_catalog(expected,copy.deepcopy(expected)))
badobs=copy.deepcopy(observed);badobs['faces']=badobs['faces'][:-1]
bad('upstream_omitted_face_even_if_catalog_agrees',lambda:d.verify_graph(nodes,root,badobs))
bad('cyclic_upstream_self_certification',lambda:d.verify_graph({'A':(['B'],lambda x:x),'B':(['A'],lambda x:x)}, {}, {'A':[],'B':[]}))
bad('missing_upstream_not_empty',lambda:d.verify_graph({'A':(['missing'],lambda x:x)}, {}, {'A':[]}))
for family in expected:
 missing=copy.deepcopy(expected);missing[family]=missing[family][:-1]
 # Hashes can always be recomputed; compare against independent expectation.
 artifact=dict(catalog=missing,catalog_sha=d.digest(missing))
 bad('omitted_whole_scope_'+family,lambda a=artifact:d.verify_catalog(expected,a['catalog']))
missing=copy.deepcopy(expected);del missing['KS']
bad('omitted_entire_table',lambda:d.verify_catalog(expected,missing))
wrong=copy.deepcopy(expected);wrong['PA'][0]['left']=[9]
bad('wrong_root_with_recomputed_hash',lambda:d.verify_catalog(expected,wrong))
empty=copy.deepcopy(facts);empty['segments']=[];es=d.expected_scopes(empty)
good('empty_call_must_exist',lambda:d.verify_catalog(es,copy.deepcopy(es)))
omitted=copy.deepcopy(es);omitted['PA']=[]
bad('empty_call_omitted',lambda:d.verify_catalog(es,omitted))
schema=json.loads((B/'data/schema.json').read_text())
good('all_29_registered_stages',lambda:d.verify_stages(schema['all_stages'],schema['all_stages']))
bad('whole_stage_omitted',lambda:d.verify_stages(schema['all_stages'],schema['all_stages'][:-1]))

# C's A/B example: both row/catalog hashes self-consistent, only expectation rejects A.
toy_expected={'table':[{'key':'A'},{'key':'B'}]};toy_one={'table':[{'key':'A'}]}
good('self_consistent_omitted_catalog_digest',lambda:d.need(d.digest(toy_one)==d.digest(copy.deepcopy(toy_one)),'digest'))
bad('C_entire_B_scope_omission',lambda:d.verify_catalog(toy_expected,toy_one))
good('C_A_and_B_complete',lambda:d.verify_catalog(toy_expected,copy.deepcopy(toy_expected)))

good('contiguous_and_explicit_empty_scope',lambda:d.stream(['A','B'],[('begin','A'),('row','A'),('end','A'),('begin','B'),('end','B')]))
for name,events in [
 ('interleave',[('begin','A'),('begin','B')]),('order',[('begin','B')]),
 ('reopen',[('begin','A'),('end','A'),('begin','A')]),('orphan',[('row','A')]),
 ('missing_end',[('begin','A'),('row','A')]),('wrong_scope_row',[('begin','A'),('row','B')])]:
 bad('scope_stream_'+name,lambda events=events:d.stream(['A','B'],events))

decls=[dict(namespace='FACE',owner=['part','p'],key='same'),dict(namespace='TARGET',owner=['part','p'],key='same')]
good('same_spelling_distinct_domains',lambda:d.resolve('FACE',['part','p'],'same',decls))
bad('wrong_namespace',lambda:d.resolve('FOOT',['part','p'],'same',decls))
bad('wrong_scope_context',lambda:d.resolve('FACE',['part','other'],'same',decls))
bad('duplicate_target_is_ambiguous',lambda:d.resolve('FACE',['part','p'],'same',decls+[decls[0]]))
bad('unresolved_forward_reference',lambda:d.resolve('FACE',['part','p'],'later',decls))
good('forward_reference_finally_unique',lambda:d.resolve('FACE',['part','p'],'later',decls+[dict(namespace='FACE',owner=['part','p'],key='later')]))
for name,value,kind in [('triple',[0,1,2],'three'),('empty',[],'empty'),('nullable',None,'nullable')]:good('shape_'+name,lambda value=value,kind=kind:d.shape(value,kind))
for name,value,kind in [('wrong_arity',[0,1],'three'),('wrong_value_shape','x','+'),('null_not_empty',None,'empty'),('boolean_index',[True],'one_list')]:bad('shape_'+name,lambda value=value,kind=kind:d.shape(value,kind))
good('index_exact_budget',lambda:d.index_reserve(20,30,50,60,90))
bad('index_table_overflow',lambda:d.index_reserve(20,31,50,60,100))
bad('index_total_overflow',lambda:d.index_reserve(20,30,50,60,89))
bad('merge_scratch_also_counts',lambda:d.index_reserve(40,40,60,40,200))

for op in ('parse_geometry','construct','solve'):bad('premarker_'+op,lambda op=op:d.Marker().op(op))
g=d.Marker();good('premarker_stream_hash_only',lambda:g.op('stream_hash'));good('premarker_registration_identity',lambda:g.op('control_identity'))
g.op('create_exclusive');bad('created_not_durable_cannot_parse',lambda:g.op('parse_geometry'))
good('creation_already_spent',lambda:d.need(g.used,'used'))
g.op('fsync_file_and_directory');good('post_durable_parse',lambda:g.op('parse_geometry'))
bad('second_marker_after_durable',lambda:g.op('create_exclusive'))
bad('damaged_existing_marker_spent',lambda:d.Marker(exists=True).op('create_exclusive'))
bad('missing_marker_but_history_spent',lambda:d.Marker(history=True).op('create_exclusive'))
mapping=json.loads((B/'data/reference_map_66.json').read_text());auditdata=json.loads((B/'data/static_audit.json').read_text())
good('66_complete_table_correspondence',lambda:d.need({t['table'] for t in mapping['tables']}=={s['table'] for s in auditdata['direct_emit_sites']} and len(mapping['tables'])==66,'tables'))
good('79_emit_variants_bound',lambda:d.need(sum(len(t['sites']) for t in mapping['tables'])==79,'sites'))
(OUT/'C_counterexamples_replayed.json').write_text(json.dumps(dict(old_fraction=old(Fraction(1,2)),new_recovered=d.untyped(d.typed(d.legacy_projection(Fraction(1,2)))),
 expected=toy_expected,omitted=toy_one,omitted_digest=d.digest(toy_one),rejected_by_independent_expectation=True),indent=2)+'\n')
(OUT/'row_five_field_example.json').write_text(json.dumps(r,indent=2)+'\n')
(OUT/'scope_fixture.json').write_text(json.dumps(dict(primitive=root,observed=observed,expected=expected),indent=2)+'\n')
result=dict(passed=len(checks),failed=0,checks=checks,opened_batch_paths=sorted(set(opened)),
 production_files_opened=[],production_imports=[],production_numeric=0,model=0,Blender=0,render=0,
 limitations=['Literal upstream recipes are analogies, not actual geometry oracle','Small recursive codecs, not production bounded implementation','No OS fsync/PID/three-process fault injection'])
(B/'data/literal_results.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(dict(passed=len(checks),failed=0,production_numeric=0)))
